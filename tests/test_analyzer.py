import tempfile
import unittest
from pathlib import Path

from cost_guard.analyzer import analyze_query_history, write_report

SAMPLE = Path(__file__).resolve().parent.parent / "sample_data" / "query_history.csv"


class TestCostGuard(unittest.TestCase):
    def test_detects_expensive_queries_and_writes_report(self) -> None:
        report = analyze_query_history(SAMPLE, credit_price_usd=3.0)
        self.assertEqual(report["query_count"], 4)
        self.assertGreater(report["total_estimated_usd"], 0)
        by_id = {f["query_id"]: set(f["issues"]) for f in report["findings"]}
        self.assertEqual(by_id["Q-1001"], {"SELECT_STAR", "CROSS_JOIN", "POOR_PARTITION_PRUNING", "REMOTE_DISK_SPILL"})
        self.assertIn("OVERSIZED_WAREHOUSE", by_id["Q-1003"])
        self.assertNotIn("Q-1002", by_id)

        with tempfile.TemporaryDirectory() as tmp:
            j, m = write_report(report, Path(tmp))
            self.assertTrue(j.is_file() and m.is_file())


if __name__ == "__main__":
    unittest.main()
