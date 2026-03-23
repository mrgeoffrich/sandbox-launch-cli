"""Main orchestration for sandbox creation.

Replaces the SKILL.md prompt-driven flow with a sequential Python
workflow that uses input() for user decisions.

Uses only Python 3 stdlib.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from sandbox_launch import docker_cmd
from sandbox_launch.environment import detect_all, print_summary
from sandbox_launch.network import apply_deny_by_default, prompt_extra_domains
from sandbox_launch.template import ensure_template


def _sandbox_name_for(project_dir: Path) -> str:
    """Derive the default sandbox name from the project directory."""
    return f"{project_dir.name}-cc"


def _confirm(prompt: str) -> bool:
    """Ask y/N confirmation. Returns True if user says yes."""
    try:
        return input(f"{prompt} [y/N]: ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


def create(
    project_dir: Path | None = None,
    name: str | None = None,
    oauth_token: str | None = None,
    extra_domains: list[str] | None = None,
    yes: bool = False,
    no_network: bool = False,
) -> None:
    """Full sandbox creation workflow."""
    project_dir = (project_dir or Path.cwd()).resolve()
    name = name or _sandbox_name_for(project_dir)

    # ── Phase 1: Detect environment ──────────────────────────────────────
    print("\nDetecting environment...\n")
    env = detect_all(project_dir)
    print_summary(env)
    print()

    if not env.get("sandbox_available"):
        print("Error: Docker Desktop Sandboxes not available.")
        print("Docker Desktop 4.58+ is required.")
        print("\nAlternative: the native /sandbox command in Claude Code provides")
        print("OS-level sandboxing but does not fully eliminate permission prompts.")
        sys.exit(1)

    # ── Phase 2: Confirm ─────────────────────────────────────────────────
    if not yes:
        print("This will create a Docker Desktop Sandbox with:")
        print(f"  Name:        {name}")
        print(f"  Project:     {project_dir}")
        print("  Template:    cc-sandbox:latest")
        print("  Network:     deny-by-default with package manager allowlist")
        print("  Isolation:   microVM with own kernel, bidirectional file sync")
        print("  Credentials: proxied via Docker Desktop (never stored in VM)")
        print()

        if not _confirm("Proceed?"):
            print("Cancelled.")
            return

        # Offer OAuth token input
        if not oauth_token:
            print()
            print("Optional: to skip in-sandbox authentication, run `claude setup-token`")
            print("in another terminal and paste the token here (or press Enter to skip):")
            try:
                token_input = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                token_input = ""
            if token_input:
                oauth_token = token_input

    # ── Phase 3, Step 1: Build template ──────────────────────────────────
    print("\nStep 1: Checking template image...")
    result = ensure_template()
    if result["action"] == "none":
        print("  Template up-to-date.")
    else:
        print(f"  Template {result['action']}.")

    # ── Phase 3, Step 2: Check existing sandboxes ────────────────────────
    print("\nStep 2: Checking existing sandboxes...")
    existing = docker_cmd.sandbox_ls()
    if name in existing:
        print(f"  Sandbox '{name}' already exists.")
        if yes:
            print("  Removing and recreating (--yes mode)...")
            docker_cmd.sandbox_rm(name)
        else:
            choice = input("  [r]euse or [d]elete and recreate? ").strip().lower()
            if choice in ("d", "delete"):
                docker_cmd.sandbox_rm(name)
                print(f"  Removed '{name}'.")
            elif choice in ("r", "reuse"):
                print(f"  Reusing '{name}'. Skipping to setup.")
            else:
                print("  Keeping existing sandbox. Skipping to setup.")

    # ── Phase 3, Step 3: Verify credentials ──────────────────────────────
    print("\nStep 3: Checking credentials...")
    if not env["github_token_set"]:
        print("  Warning: GH_TOKEN / GITHUB_TOKEN not set.")
        print("  gh CLI and git push won't work inside the sandbox.")
    elif not env["github_token_in_profile"]:
        print("  Warning: GitHub token found in session but NOT in shell profile.")
        print("  The Docker Desktop daemon reads env vars from your profile, not")
        print("  the active terminal. Add to ~/.zshrc or ~/.bashrc and restart Docker.")
    else:
        print("  GitHub token: OK (set and in profile)")

    if env.get("api_key_set"):
        print("  Note: ANTHROPIC_API_KEY is set but not needed — credentials")
        print("  are proxied by Docker Desktop.")

    # ── Phase 3, Step 4: Launch sandbox ──────────────────────────────────
    # Only launch if it wasn't reused above
    current_sandboxes = docker_cmd.sandbox_ls()
    if name not in current_sandboxes:
        print(f"\nStep 4: Launching sandbox '{name}'...")
        if not docker_cmd.sandbox_run(name, "cc-sandbox:latest", str(project_dir)):
            print("Error: failed to launch sandbox.", file=sys.stderr)
            sys.exit(1)
        print("  Sandbox launched.")
    else:
        print(f"\nStep 4: Sandbox '{name}' is running.")

    # ── Phase 3, Step 5: Run setup script ────────────────────────────────
    print("\nStep 5: Configuring sandbox...")

    # Stage Starship config if it exists on host
    starship_src = Path.home() / ".config" / "starship.toml"
    if starship_src.is_file():
        shutil.copy2(str(starship_src), str(project_dir / ".starship.toml"))

    # Stage the setup script
    setup_src = Path(__file__).resolve().parent / "setup.py"
    setup_dst = project_dir / ".setup-sandbox.py"
    shutil.copy2(str(setup_src), str(setup_dst))

    # Build env vars for the setup script
    exec_env: dict[str, str] = {}
    gh_token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if gh_token:
        exec_env["GH_TOKEN"] = gh_token
    if oauth_token:
        exec_env["CLAUDE_CODE_OAUTH_TOKEN"] = oauth_token

    # Run inside sandbox
    rc, output = docker_cmd.sandbox_exec(
        name,
        ["python3", str(setup_dst), str(project_dir), name],
        env=exec_env,
    )
    if output:
        print(output)

    # Clean up staged files
    setup_dst.unlink(missing_ok=True)
    (project_dir / ".starship.toml").unlink(missing_ok=True)

    # ── Phase 3, Step 6: Configure network ───────────────────────────────
    if not no_network:
        print("\nStep 6: Configuring network policy...")
        pkg_managers = env.get("package_managers", [])
        if isinstance(pkg_managers, str):
            pkg_managers = [p for p in pkg_managers.split(",") if p]

        all_extra = list(extra_domains or [])
        if not yes:
            user_domains = prompt_extra_domains()
            all_extra.extend(user_domains)

        if apply_deny_by_default(name, pkg_managers, all_extra):
            print("  Network policy applied: deny-by-default with allowlist.")
            if pkg_managers:
                print(f"  Package managers: {', '.join(pkg_managers)}")
            if all_extra:
                print(f"  Extra domains: {', '.join(all_extra)}")
        else:
            print("  Warning: failed to apply network policy.", file=sys.stderr)
    else:
        print("\nStep 6: Skipped network configuration (--no-network).")

    # ── Phase 3, Step 7: Summary ─────────────────────────────────────────
    print()
    print("=" * 60)
    print("Sandbox ready!")
    print("=" * 60)
    print()
    print(f"  Name:      {name}")
    print(f"  Project:   {project_dir}")
    print("  Files:     bidirectional sync with host")
    print("  Creds:     proxied (never stored in VM)")
    if oauth_token:
        print("  Auth:      pre-configured (Claude auto-starts on first shell entry)")
    print(f"  Title:     \U0001f512 {name}")
    print()
    print("To shell into your sandbox:")
    print(f"  docker sandbox exec -it {name} bash")
    print()
    print("To monitor blocked network traffic:")
    print(f"  python3 -m sandbox_launch monitor {name}")
    print()
    print("Management commands:")
    print(f"  docker sandbox ls")
    print(f"  docker sandbox stop {name}")
    print(f"  docker sandbox rm {name}")
    print()
