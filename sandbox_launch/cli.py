"""CLI argument parsing and subcommand dispatch.

Provides the `python3 -m sandbox_launch` interface with subcommands:
  create   - Full sandbox creation workflow (default)
  monitor  - Interactive network traffic monitor
  detect   - Print environment detection results
  build    - Build/check the template image

Uses only Python 3 stdlib.
"""

import argparse
import sys
from pathlib import Path


def cmd_create(args: argparse.Namespace) -> None:
    from sandbox_launch.orchestrator import create

    create(
        project_dir=Path(args.project_dir) if args.project_dir else None,
        name=args.name,
        oauth_token=args.oauth_token,
        extra_domains=args.extra_domains,
        yes=args.yes,
        no_network=args.no_network,
    )


def cmd_monitor(args: argparse.Namespace) -> None:
    from sandbox_launch.monitor import main as monitor_main

    monitor_main(sandbox_name=args.sandbox_name)


def cmd_detect(args: argparse.Namespace) -> None:
    from sandbox_launch.environment import detect_all, print_summary

    project_dir = Path(args.project_dir) if args.project_dir else None
    env = detect_all(project_dir)
    print()
    print_summary(env)
    print()


def cmd_build(args: argparse.Namespace) -> None:
    from sandbox_launch.template import ensure_template

    result = ensure_template()
    action = result["action"]
    if action == "none":
        print("Template is up-to-date.")
    else:
        print(f"Template {action}: {result['image']}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="sandbox_launch",
        description="Create and manage Docker Desktop Sandboxes for Claude Code.",
    )
    subparsers = parser.add_subparsers(dest="command")

    # ── create ───────────────────────────────────────────────────────────
    create_p = subparsers.add_parser(
        "create", help="Create a new sandbox (default)"
    )
    create_p.add_argument(
        "--project-dir", default=None,
        help="Project directory to mount (default: current directory)",
    )
    create_p.add_argument(
        "--name", default=None,
        help="Sandbox name (default: <dirname>-cc)",
    )
    create_p.add_argument(
        "--oauth-token", default=None,
        help="Claude Code OAuth token for headless auth",
    )
    create_p.add_argument(
        "--extra-domains", nargs="*", default=None,
        help="Additional domains to allow through the firewall",
    )
    create_p.add_argument(
        "--no-network", action="store_true",
        help="Skip network policy configuration",
    )
    create_p.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip confirmation prompts",
    )
    create_p.set_defaults(func=cmd_create)

    # ── monitor ──────────────────────────────────────────────────────────
    monitor_p = subparsers.add_parser(
        "monitor", help="Interactive network traffic monitor"
    )
    monitor_p.add_argument(
        "sandbox_name", nargs="?", default=None,
        help="Sandbox name (auto-selects if only one exists)",
    )
    monitor_p.set_defaults(func=cmd_monitor)

    # ── detect ───────────────────────────────────────────────────────────
    detect_p = subparsers.add_parser(
        "detect", help="Detect and print environment info"
    )
    detect_p.add_argument(
        "--project-dir", default=None,
        help="Project directory to inspect (default: current directory)",
    )
    detect_p.set_defaults(func=cmd_detect)

    # ── build ────────────────────────────────────────────────────────────
    build_p = subparsers.add_parser(
        "build", help="Build or check the template image"
    )
    build_p.set_defaults(func=cmd_build)

    args = parser.parse_args()

    # Default to 'create' if no subcommand given
    if args.command is None:
        args = parser.parse_args(["create"])

    args.func(args)
