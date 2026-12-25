"""CLI for Snowflake Cost Guard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import analyze_query_history, write_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="snowflake-cost-guard", description="Analyze Snowflake QUERY_HISTORY CSV exports.")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("analyze", help="Compute credit burn and flag expensive queries.")
    cmd.add_argument("--history", type=Path, required=True)
    cmd.add_argument("--out", type=Path, default=Path("artifacts"))
    cmd.add_argument("--credit-price", type=float, default=3.0)
    cmd.add_argument("--max-usd", type=float, default=None, help="Exit non-zero if estimated spend exceeds budget.")
    args = parser.parse_args(argv)

    report = analyze_query_history(args.history, credit_price_usd=args.credit_price)
    json_path, md_path = write_report(report, args.out)
    print(json.dumps({"total_estimated_usd": report["total_estimated_usd"], "flagged_queries": len(report["findings"]), "markdown": str(md_path), "json": str(json_path)}, indent=2))
    if args.max_usd is not None and report["total_estimated_usd"] > args.max_usd:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
