import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ebs_audit import build_report, summarize_report, write_csv

ACCOUNTS = [
    {
        "account_id": "111111111111",
        "account_name": "development",
        "region": "us-east-1",
        "volumes": [
            {"VolumeId": "vol-a", "State": "available", "Size": 100,
             "VolumeType": "gp3", "CreateTime": "2026-01-01T00:00:00Z"},
            {"VolumeId": "vol-b", "State": "available", "Size": 50,
             "VolumeType": "gp2", "CreateTime": "2026-01-02T00:00:00Z"},
            {"VolumeId": "vol-new", "State": "available", "Size": 500,
             "VolumeType": "gp3", "CreateTime": "2026-10-28T00:00:00Z"},
        ],
    },
    {
        "account_id": "222222222222",
        "account_name": "staging",
        "region": "eu-west-1",
        "volumes": [
            {"VolumeId": "vol-c", "State": "available", "Size": 50,
             "VolumeType": "gp3", "CreateTime": "2026-01-03T00:00:00Z"},
        ],
    },
]


def make_report():
    return build_report(ACCOUNTS, older_than_days=30, rate=0.10,
                        now=datetime(2026, 10, 29, tzinfo=timezone.utc))


class ReportSummaryTests(unittest.TestCase):
    def test_summary_groups_by_account_region_and_type(self):
        summary = make_report()["summary"]
        self.assertEqual(summary["by_account"]["111111111111"]["volume_count"], 2)
        self.assertEqual(
            summary["by_account"]["111111111111"]["estimated_monthly_cost_usd"],
            15.0)
        self.assertEqual(summary["by_region"]["eu-west-1"]["size_gib"], 50)
        self.assertEqual(summary["by_volume_type"]["gp3"]["volume_count"], 2)
        # Highest-cost account is listed first for triage.
        self.assertEqual(next(iter(summary["by_account"])), "111111111111")

    def test_largest_volumes_excludes_too_new_volume(self):
        self.assertEqual(make_report()["summary"]["largest_volumes"],
                         ["vol-a", "vol-b", "vol-c"])

    def test_empty_report_summarizes_cleanly(self):
        summary = summarize_report({"volumes": []})
        self.assertEqual(summary["by_account"], {})
        self.assertEqual(summary["largest_volumes"], [])

    def test_csv_is_sorted_by_cost_descending(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.csv"
            write_csv(path, make_report())
            with path.open(newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual([r["volume_id"] for r in rows],
                         ["vol-a", "vol-b", "vol-c"])
        self.assertEqual(rows[0]["estimated_monthly_cost_usd"], "10.0")


if __name__ == "__main__":
    unittest.main()
