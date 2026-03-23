"""Tests for network allowlist building."""

from sandbox_launch.allowlist import INFRA_DOMAINS
from sandbox_launch.network import build_allowlist


def test_build_allowlist_infra_only():
    domains = build_allowlist([], [])
    assert domains == INFRA_DOMAINS


def test_build_allowlist_with_npm():
    domains = build_allowlist(["npm"], [])
    assert "registry.npmjs.org" in domains
    assert "*.npmjs.org" in domains
    # Infra domains still present
    assert "api.anthropic.com" in domains


def test_build_allowlist_with_extras():
    domains = build_allowlist([], ["api.example.com", "cdn.example.com"])
    assert "api.example.com" in domains
    assert "cdn.example.com" in domains


def test_build_allowlist_deduplicates():
    # github domains are in both INFRA and the github package manager
    domains = build_allowlist(["github"], [])
    github_count = domains.count("github.com")
    assert github_count == 1


def test_build_allowlist_preserves_order():
    domains = build_allowlist(["pip"], ["custom.example.com"])
    # Infra first, then package manager, then extras
    anthropic_idx = domains.index("api.anthropic.com")
    pypi_idx = domains.index("pypi.org")
    custom_idx = domains.index("custom.example.com")
    assert anthropic_idx < pypi_idx < custom_idx


def test_build_allowlist_unknown_package_manager():
    # Unknown package manager should not crash
    domains = build_allowlist(["unknown_pm"], [])
    assert domains == INFRA_DOMAINS


def test_build_allowlist_empty_extra_stripped():
    domains = build_allowlist([], ["  ", ""])
    assert domains == INFRA_DOMAINS
