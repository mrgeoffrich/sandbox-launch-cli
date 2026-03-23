"""Network allowlist domain mapping for Docker Desktop Sandboxes.

Transcribed from the network-allowlist.md reference file. Infrastructure
domains are always included; package manager domains are added based on
detected project files.
"""

from __future__ import annotations

INFRA_DOMAINS: list[str] = [
    "api.anthropic.com",
    "statsig.anthropic.com",
    "statsig.com",
    "sentry.io",
    "mcp-proxy.anthropic.com",
    "github.com",
    "*.github.com",
    "*.githubusercontent.com",
    "docker.io",
    "*.docker.io",
    "registry-1.docker.io",
    "auth.docker.io",
    "production.cloudflare.docker.com",
    "*.r2.cloudflarestorage.com",
]

PACKAGE_MANAGER_DOMAINS: dict[str, list[str]] = {
    "npm": ["registry.npmjs.org", "*.npmjs.org"],
    "yarn": ["registry.yarnpkg.com", "*.npmjs.org"],
    "pnpm": ["registry.npmjs.org"],
    "pip": ["pypi.org", "files.pythonhosted.org"],
    "bundler": ["rubygems.org", "index.rubygems.org"],
    "go": ["proxy.golang.org", "sum.golang.org", "storage.googleapis.com"],
    "cargo": ["crates.io", "static.crates.io", "index.crates.io"],
    "github": ["github.com", "*.github.com", "*.githubusercontent.com"],
}
