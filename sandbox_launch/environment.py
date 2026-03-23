"""Detect Docker environment for sandbox creation.

Checks OS, Docker version, sandbox availability, credentials, project
info, and package managers. Returns a dict of findings.

Uses only Python 3 stdlib.
"""

from __future__ import annotations

import os
import platform
from pathlib import Path

from sandbox_launch import docker_cmd


def detect_os() -> str:
    return platform.system()


def detect_docker() -> dict:
    info = {
        "docker_installed": False,
        "docker_version": "none",
        "docker_running": False,
        "docker_platform": "none",
    }

    rc, version = docker_cmd.run(["docker", "--version"])
    if rc != 0:
        return info

    info["docker_installed"] = True
    info["docker_version"] = version.split("\n")[0] if version else "unknown"

    rc, _ = docker_cmd.run(["docker", "info"])
    if rc != 0:
        return info

    info["docker_running"] = True
    rc, plat = docker_cmd.run(
        ["docker", "version", "--format", "{{.Server.Platform.Name}}"]
    )
    info["docker_platform"] = plat if rc == 0 and plat else "unknown"

    return info


def detect_sandbox() -> dict:
    info = {"sandbox_available": False, "existing_sandboxes": ""}

    rc, output = docker_cmd.run(["docker", "sandbox", "ls"])
    if rc != 0:
        return info

    info["sandbox_available"] = True
    names = docker_cmd.sandbox_ls()
    if names:
        info["existing_sandboxes"] = ",".join(names)

    return info


def _token_in_shell_profile(token_name: str) -> bool:
    """Check if a token is exported in the user's shell profile."""
    home = Path.home()
    for rc in (".zshrc", ".bashrc", ".bash_profile", ".profile"):
        rc_path = home / rc
        if rc_path.is_file():
            try:
                content = rc_path.read_text()
                if f"export {token_name}=" in content:
                    return True
            except OSError:
                continue
    return False


def detect_credentials() -> dict:
    gh_token_env = bool(
        os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    )
    gh_token_profile = _token_in_shell_profile(
        "GH_TOKEN"
    ) or _token_in_shell_profile("GITHUB_TOKEN")
    return {
        "api_key_set": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "github_token_set": gh_token_env,
        "github_token_in_profile": gh_token_profile,
    }


def detect_project(project_dir: Path | None = None) -> dict:
    cwd = project_dir or Path.cwd()
    info = {
        "project_dir": str(cwd),
        "git_repo": False,
        "git_branch": "",
    }

    rc, _ = docker_cmd.run(["git", "rev-parse", "--is-inside-work-tree"])
    if rc == 0:
        info["git_repo"] = True
        rc, branch = docker_cmd.run(["git", "branch", "--show-current"])
        info["git_branch"] = branch if rc == 0 and branch else "detached"

    return info


def detect_package_managers(project_dir: Path | None = None) -> list[str]:
    cwd = project_dir or Path.cwd()
    managers = []

    if (cwd / "package.json").exists():
        managers.append("npm")
    if (cwd / "yarn.lock").exists():
        managers.append("yarn")
    if (cwd / "pnpm-lock.yaml").exists():
        managers.append("pnpm")
    if any(
        (cwd / f).exists()
        for f in ("requirements.txt", "pyproject.toml", "Pipfile")
    ):
        managers.append("pip")
    if (cwd / "Gemfile").exists():
        managers.append("bundler")
    if (cwd / "go.mod").exists():
        managers.append("go")
    if (cwd / "Cargo.toml").exists():
        managers.append("cargo")
    if (cwd / ".git").is_dir():
        managers.append("github")

    return managers


def detect_all(project_dir: Path | None = None) -> dict:
    """Run all detection checks and return a combined dict."""
    results: dict = {"os": detect_os()}

    docker = detect_docker()
    results.update(docker)

    if docker["docker_running"]:
        results.update(detect_sandbox())
    else:
        results["sandbox_available"] = False
        results["existing_sandboxes"] = ""

    results.update(detect_credentials())
    results.update(detect_project(project_dir))
    results["package_managers"] = detect_package_managers(project_dir)

    return results


def print_summary(env: dict) -> None:
    """Print a human-readable summary of the environment."""
    print(f"  OS:              {env['os']}")
    print(f"  Docker:          {env['docker_version']}")
    print(f"  Docker running:  {env['docker_running']}")
    print(f"  Platform:        {env['docker_platform']}")
    print(f"  Sandboxes:       {'available' if env['sandbox_available'] else 'NOT available'}")

    if env.get("existing_sandboxes"):
        print(f"  Existing:        {env['existing_sandboxes']}")

    print(f"  GitHub token:    {'set' if env['github_token_set'] else 'not set'}"
          f"{' (in profile)' if env['github_token_in_profile'] else ''}")

    pkg = env.get("package_managers", [])
    if pkg:
        labels = ", ".join(pkg) if isinstance(pkg, list) else pkg
        print(f"  Package mgrs:    {labels}")

    print(f"  Project dir:     {env['project_dir']}")
    if env["git_repo"]:
        print(f"  Git branch:      {env['git_branch']}")
