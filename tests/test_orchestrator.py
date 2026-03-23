"""Tests for orchestrator helper functions."""

from pathlib import Path

from sandbox_launch.orchestrator import _sandbox_name_for


def test_sandbox_name_from_dir():
    assert _sandbox_name_for(Path("/home/user/my-project")) == "my-project-cc"


def test_sandbox_name_from_nested_dir():
    assert _sandbox_name_for(Path("/a/b/c/deep-project")) == "deep-project-cc"


def test_sandbox_name_simple():
    assert _sandbox_name_for(Path("/app")) == "app-cc"
