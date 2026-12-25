"""Analyze warehouse QUERY_HISTORY CSV exports for credit waste and optimization opportunities."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

# Standard Snowflake credits per hour per warehouse size
CREDITS_PER_HOUR: dict[str, float] = {
    "XSMALL": 1.0,
    "SMALL": 2.0,
    "MEDIUM": 4.0,
    "LARGE": 8.0,
    "XLARGE": 16.0,
    "2XLARGE": 32.0,
}


def analyze_query_history(csv_path: Path, credit_price_usd: float = 3.0) -> dict[str, Any]:
    by_warehouse: dict[str, float] = defaultdict(float)
    by_role: dict[str, float] = defaultdict(float)
    findings: list[dict[str, Any]] = []
    total_credits = 0.0
    query_count = 0

    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            query_count += 1
            qid = row["query_id"]
            warehouse = row["warehouse_name"]
            size = row["warehouse_size"].strip().upper()
            role = row["role_name"]
            exec_sec = float(row["execution_seconds"])
            bytes_scanned = float(row["bytes_scanned"])
            partitions_scanned = int(row["partitions_scanned"])
            partitions_total = max(1, int(row["partitions_total"]))
            remote_spill_bytes = float(row["bytes_spilled_to_remote_storage"])
            sql = row["query_text"]
            upper_sql = " ".join(sql.split()).upper()

            rate = CREDITS_PER_HOUR.get(size, 1.0)
            credits = (exec_sec / 3600.0) * rate
            total_credits += credits
            by_warehouse[warehouse] += credits
            by_role[role] += credits

            issues: list[str] = []
            if re.search(r"\bSELECT\s+\*", upper_sql):
                issues.append("SELECT_STAR")
            if re.search(r"\bCROSS\s+JOIN\b", upper_sql):
                issues.append("CROSS_JOIN")
            prune_ratio = partitions_scanned / partitions_total
            if partitions_total >= 100 and prune_ratio >= 0.8:
                issues.append("POOR_PARTITION_PRUNING")
            if remote_spill_bytes > 0:
                issues.append("REMOTE_DISK_SPILL")
            if exec_sec >= 120 and size in {"LARGE", "XLARGE", "2XLARGE"} and bytes_scanned < 5e8:
                issues.append("OVERSIZED_WAREHOUSE")

            if issues:
                findings.append(
                    {
                        "query_id": qid,
                        "warehouse": warehouse,
                        "warehouse_size": size,
                        "role": role,
                        "estimated_credits": round(credits, 4),
                        "estimated_usd": round(credits * credit_price_usd, 2),
                        "scan_pct": round(prune_ratio * 100, 1),
                        "issues": issues,
                    }
                )

    findings.sort(key=lambda item: (-item["estimated_credits"], item["query_id"]))
    return {
        "query_count": query_count,
        "credit_price_usd": credit_price_usd,
        "total_estimated_credits": round(total_credits, 4),
        "total_estimated_usd": round(total_credits * credit_price_usd, 2),
        "credits_by_warehouse": {k: round(v, 4) for k, v in sorted(by_warehouse.items(), key=lambda kv: -kv[1])},
        "credits_by_role": {k: round(v, 4) for k, v in sorted(by_role.items(), key=lambda kv: -kv[1])},
        "findings": findings,
    }


def write_report(report: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "cost_report.json"
    md_path = out_dir / "cost_report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Warehouse FinOps Report",
        "",
        f"- **Queries analyzed:** `{report['query_count']}`",
        f"- **Estimated total credits:** `{report['total_estimated_credits']:.4f}` (`${report['total_estimated_usd']:.2f}` at `${report['credit_price_usd']:.2f}`/credit)",
        "",
        "## Credits by Warehouse",
        "",
        "| Warehouse | Credits |",
        "| --- | --- |",
    ]
    for wh, cred in report["credits_by_warehouse"].items():
        lines.append(f"| `{wh}` | `{cred:.4f}` |")

    lines.extend(["", "## Flagged Queries", "", "| Query | Warehouse | Size | Est. USD | Scan % | Issues |", "| --- | --- | --- | --- | --- | --- |"])
    for f in report["findings"]:
        lines.append(
            f"| `{f['query_id']}` | `{f['warehouse']}` | `{f['warehouse_size']}` | `${f['estimated_usd']:.2f}` | {f['scan_pct']}% | `{', '.join(f['issues'])}` |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path
