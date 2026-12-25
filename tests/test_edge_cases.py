"""Edge-case tests for Snowflake Cost Guard."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from cost_guard.analyzer import analyze_query_history


class TestCostGuardEdgeCases(unittest.TestCase):
    def test_zero_total_partitions_never_divides_by_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "qh.csv"
            with p.open("w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["query_id", "warehouse_name", "warehouse_size", "role_name", "execution_seconds", "bytes_scanned", "partitions_scanned", "partitions_total", "bytes_spilled_to_remote_storage", "query_text"])
                w.writerow(["Q-1", "WH_A", "UNKNOWN", "ROLE_X", "10", "0", "0", "0", "0", "SELECT 1"])
            rep = analyze_query_history(p)
            self.assertEqual(rep["query_count"], 1)
            self.assertEqual(rep["findings"], [])

    def test_cli_budget_gate_returns_nonzero_when_exceeded(self) -> None:
        from cost_guard.cli import main
        sample = Path(__file__).resolve().parent.parent / "sample_data" / "query_history.csv"
        with tempfile.TemporaryDirectory() as tmp:
            rc = main(["analyze", "--history", str(sample), "--out", tmp, "--max-usd", "0.01"])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
