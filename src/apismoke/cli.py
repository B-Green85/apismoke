"""CLI entry point for apismoke."""

from __future__ import annotations

import argparse
import sys

from apismoke.config import ConfigError, load_config, resolve_base_url
from apismoke.output import format_human, format_json
from apismoke.runner import run_checks

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_CONFIG_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apismoke",
        description="Fast API smoke-check CLI with CI-friendly exit codes",
    )
    sub = parser.add_subparsers(dest="command")

    run_parser = sub.add_parser("run", help="Run smoke checks")
    run_parser.add_argument(
        "--config",
        default="apismoke.json",
        help="Path to config file (default: apismoke.json)",
    )
    run_parser.add_argument(
        "--base-url",
        default=None,
        help="Base URL override (takes precedence over config)",
    )
    run_parser.add_argument(
        "--bearer-token",
        default=None,
        help="Bearer token for Authorization header",
    )
    run_parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Request timeout in seconds (default: 10)",
    )
    run_parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output results as JSON",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return EXIT_CONFIG_ERROR

    if args.command == "run":
        return _cmd_run(args)

    return EXIT_CONFIG_ERROR


def _cmd_run(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config)
        base_url = resolve_base_url(config, args.base_url)
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return EXIT_CONFIG_ERROR

    results = run_checks(
        base_url=base_url,
        endpoints=config["endpoints"],
        timeout=args.timeout,
        bearer_token=args.bearer_token,
    )

    if args.json_output:
        print(format_json(results))
    else:
        print(format_human(results))

    all_passed = all(r["passed"] for r in results)
    return EXIT_OK if all_passed else EXIT_FAIL


def cli() -> None:
    """Entry point that calls sys.exit with the return code."""
    sys.exit(main())


if __name__ == "__main__":
    cli()
