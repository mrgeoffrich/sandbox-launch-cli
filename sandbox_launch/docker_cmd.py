"""Thin subprocess wrapper for Docker CLI commands.

Centralises all docker/docker-sandbox subprocess calls so the rest of the
package never shells out directly.

Uses only Python 3 stdlib.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], timeout: int = 10) -> tuple[int, str]:
    """Run a command and return (returncode, stdout). Never raises."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode, result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return 1, ""


def sandbox_ls() -> list[str]:
    """Return list of sandbox names."""
    rc, output = run(["docker", "sandbox", "ls", "--format", "{{.Name}}"])
    if rc != 0 or not output:
        return []
    return [n.strip() for n in output.splitlines() if n.strip()]


def sandbox_run(name: str, template: str, project_dir: str) -> bool:
    """Create and start a sandbox. Returns True on success."""
    rc, output = run(
        ["docker", "sandbox", "run", "--name", name, "-t", template,
         "claude", project_dir],
        timeout=120,
    )
    if rc != 0:
        print(f"Error launching sandbox: {output}", file=sys.stderr)
    return rc == 0


def sandbox_exec(
    name: str, cmd: list[str], env: dict[str, str] | None = None
) -> tuple[int, str]:
    """Execute a command inside a sandbox. Returns (returncode, stdout)."""
    full_cmd = ["docker", "sandbox", "exec"]
    for key, val in (env or {}).items():
        full_cmd.extend(["-e", f"{key}={val}"])
    full_cmd.append(name)
    full_cmd.extend(cmd)
    return run(full_cmd, timeout=60)


def sandbox_rm(name: str) -> bool:
    """Remove a sandbox. Returns True on success."""
    rc, _ = run(["docker", "sandbox", "rm", name])
    return rc == 0


def sandbox_stop(name: str) -> bool:
    """Stop a sandbox. Returns True on success."""
    rc, _ = run(["docker", "sandbox", "stop", name])
    return rc == 0


def sandbox_network_proxy(
    name: str, policy: str, allow_hosts: list[str]
) -> bool:
    """Apply network proxy policy with allowlist. Returns True on success."""
    cmd = ["docker", "sandbox", "network", "proxy", name, "--policy", policy]
    for host in allow_hosts:
        cmd.extend(["--allow-host", host])
    rc, output = run(cmd, timeout=30)
    if rc != 0:
        print(f"Error configuring network: {output}", file=sys.stderr)
    return rc == 0


def docker_build(context_dir: str, tag: str, build_args: dict[str, str] | None = None) -> bool:
    """Build a Docker image. Returns True on success."""
    cmd = ["docker", "build"]
    for key, val in (build_args or {}).items():
        cmd.extend(["--build-arg", f"{key}={val}"])
    cmd.extend(["-t", tag, context_dir])
    rc, output = run(cmd, timeout=300)
    if rc != 0:
        print(f"Error building image: {output}", file=sys.stderr)
    return rc == 0


def docker_pull(image: str) -> bool:
    """Pull a Docker image. Returns True on success."""
    rc, _ = run(["docker", "pull", image], timeout=120)
    return rc == 0


def docker_inspect(image: str, format_str: str) -> str:
    """Inspect a Docker image with a format string. Returns output or empty string."""
    rc, output = run(["docker", "inspect", "--format", format_str, image])
    return output if rc == 0 else ""


def docker_image_exists(image: str) -> bool:
    """Check if a Docker image exists locally."""
    rc, _ = run(["docker", "image", "inspect", image])
    return rc == 0
