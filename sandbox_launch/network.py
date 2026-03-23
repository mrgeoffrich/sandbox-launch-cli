"""Network policy configuration for Docker Desktop Sandboxes.

Builds and applies deny-by-default network policies with domain
allowlists based on detected package managers.

Uses only Python 3 stdlib.
"""

from __future__ import annotations

from sandbox_launch import docker_cmd
from sandbox_launch.allowlist import INFRA_DOMAINS, PACKAGE_MANAGER_DOMAINS


def build_allowlist(package_managers: list[str], extra_domains: list[str] | None = None) -> list[str]:
    """Build a deduplicated allowlist from infra + package managers + extras."""
    seen: set[str] = set()
    domains: list[str] = []

    for d in INFRA_DOMAINS:
        if d not in seen:
            seen.add(d)
            domains.append(d)

    for pm in package_managers:
        for d in PACKAGE_MANAGER_DOMAINS.get(pm, []):
            if d not in seen:
                seen.add(d)
                domains.append(d)

    for d in (extra_domains or []):
        d = d.strip()
        if d and d not in seen:
            seen.add(d)
            domains.append(d)

    return domains


def apply_deny_by_default(
    sandbox_name: str,
    package_managers: list[str],
    extra_domains: list[str] | None = None,
) -> bool:
    """Apply deny-by-default policy with computed allowlist."""
    domains = build_allowlist(package_managers, extra_domains)
    return docker_cmd.sandbox_network_proxy(sandbox_name, "deny", domains)


def prompt_extra_domains() -> list[str]:
    """Ask the user if their project calls external APIs."""
    print("\nDoes this project call any external APIs?")
    print("Enter domain names separated by spaces, or press Enter to skip:")
    try:
        response = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        return []
    if not response:
        return []
    return response.split()
