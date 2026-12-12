"""Command-line entry point for the Blackrock Business Database."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from bbdb import __version__

PLACEHOLDER = "not implemented yet - Phase 1"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser with the planned pipeline commands."""
    parser = argparse.ArgumentParser(
        prog="bbdb",
        description="Blackrock Business Database pipeline.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    towns = subparsers.add_parser("towns", help="Validate or list town configuration.")
    towns.add_argument("action", choices=["validate", "list"])
    towns.add_argument("town", nargs="?", help="Town id, e.g. blackrock")

    commands: dict[str, argparse.ArgumentParser] = {}
    for name, help_text in (
        ("ingest", "Collect raw records from one or more sources."),
        ("normalize", "Normalize names, contacts, addresses and categories."),
        ("match", "Find duplicate business records."),
        ("resolve", "Choose master values and detect conflicts."),
        ("export", "Write Excel, CSV and SQLite outputs."),
        ("qa", "Run data-quality checks and report metrics."),
        ("refresh", "Incremental update of an existing town database."),
    ):
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument("--town", default="blackrock", help="Town id (default: blackrock)")
        commands[name] = command

    commands["ingest"].add_argument(
        "--source", action="append", default=[], help="Source id; repeatable"
    )
    commands["export"].add_argument(
        "--format", action="append", default=[], help="Output format: xlsx, csv or sqlite"
    )

    review = subparsers.add_parser("review", help="Export or import the manual review queue.")
    review.add_argument("action", choices=["export", "import"])
    review.add_argument("--town", default="blackrock", help="Town id (default: blackrock)")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    print(f"{args.command}: {PLACEHOLDER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
