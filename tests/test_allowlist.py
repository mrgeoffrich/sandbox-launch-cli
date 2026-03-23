"""Tests for allowlist domain mapping."""

from sandbox_launch.allowlist import INFRA_DOMAINS, PACKAGE_MANAGER_DOMAINS


def test_infra_domains_includes_anthropic():
    assert "api.anthropic.com" in INFRA_DOMAINS


def test_infra_domains_includes_docker():
    assert "registry-1.docker.io" in INFRA_DOMAINS
    assert "*.docker.io" in INFRA_DOMAINS


def test_infra_domains_includes_github():
    assert "github.com" in INFRA_DOMAINS


def test_package_manager_npm():
    assert "npm" in PACKAGE_MANAGER_DOMAINS
    assert "registry.npmjs.org" in PACKAGE_MANAGER_DOMAINS["npm"]


def test_package_manager_pip():
    assert "pip" in PACKAGE_MANAGER_DOMAINS
    assert "pypi.org" in PACKAGE_MANAGER_DOMAINS["pip"]
    assert "files.pythonhosted.org" in PACKAGE_MANAGER_DOMAINS["pip"]


def test_package_manager_go():
    assert "go" in PACKAGE_MANAGER_DOMAINS
    assert "proxy.golang.org" in PACKAGE_MANAGER_DOMAINS["go"]


def test_package_manager_cargo():
    assert "cargo" in PACKAGE_MANAGER_DOMAINS
    assert "crates.io" in PACKAGE_MANAGER_DOMAINS["cargo"]


def test_all_package_managers_have_domains():
    for pm, domains in PACKAGE_MANAGER_DOMAINS.items():
        assert len(domains) > 0, f"{pm} has no domains"
