import csv
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = int(os.environ.get("MR_SEED", "42"))
CASES = max(20, int(os.environ.get("MR_CASES", "25")))


def run_cli(*args):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    proc = subprocess.run(
        [sys.executable, "-m", "sahyatri_search", *args, "--json"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(f"CLI failed ({args}): {proc.stderr}")
    return json.loads(proc.stdout)


def sample_queries():
    cities_path = ROOT / "timetable" / "cities.csv"
    with cities_path.open(encoding="utf-8") as f:
        names = [row["name"] for row in csv.DictReader(f)]
    dates = [f"2027-01-{d:02d}" for d in range(11, 18)]
    pairs = []
    for i, o in enumerate(names):
        for j, d in enumerate(names):
            if i != j:
                pairs.append((o, d, dates[(i + j + SEED) % len(dates)]))
    return pairs[:CASES]


class MetamorphicSearchTests(unittest.TestCase):
    def test_mr1_max_price_subset(self):
        for origin, dest, date in sample_queries():
            with self.subTest(origin=origin, dest=dest, date=date):
                base = run_cli(origin, dest, date, "--page-size", "50")
                capped = run_cli(origin, dest, date, "--max-price", "900", "--page-size", "50")
                self.assertLessEqual(capped["total"], base["total"])
                for item in capped["items"]:
                    self.assertLessEqual(item["price"], 900)

    def test_mr2_min_seats_subset(self):
        for origin, dest, date in sample_queries():
            with self.subTest(origin=origin, dest=dest, date=date):
                base = run_cli(origin, dest, date, "--page-size", "50")
                filtered = run_cli(origin, dest, date, "--min-seats", "5", "--page-size", "50")
                self.assertLessEqual(filtered["total"], base["total"])
                for item in filtered["items"]:
                    self.assertGreaterEqual(item["seats_left"], 5)

    def test_mr3_bus_type_subset(self):
        for origin, dest, date in sample_queries():
            with self.subTest(origin=origin, dest=dest, date=date):
                base = run_cli(origin, dest, date, "--page-size", "50")
                filtered = run_cli(origin, dest, date, "--bus-type", "AC Sleeper", "--page-size", "50")
                self.assertLessEqual(filtered["total"], base["total"])
                for item in filtered["items"]:
                    for leg in item["legs"]:
                        self.assertEqual(leg["bus_type"], "AC Sleeper")

    def test_mr4_allow_change_keeps_direct(self):
        for origin, dest, date in sample_queries():
            with self.subTest(origin=origin, dest=dest, date=date):
                direct_only = run_cli(origin, dest, date, "--page-size", "50")
                with_change = run_cli(origin, dest, date, "--allow-change", "--page-size", "50")
                change_keys = {
                    (tuple(it["trip_ids"]), it["departs_at"], it["price"])
                    for it in with_change["items"]
                }
                for it in direct_only["items"]:
                    key = (tuple(it["trip_ids"]), it["departs_at"], it["price"])
                    self.assertIn(key, change_keys)

    def test_mr5_paging_completeness(self):
        for origin, dest, date in sample_queries():
            with self.subTest(origin=origin, dest=dest, date=date):
                first = run_cli(origin, dest, date, "--page", "1", "--page-size", "2")
                collected = list(first["items"])
                for p in range(2, first["pages"] + 1):
                    nxt = run_cli(origin, dest, date, "--page", str(p), "--page-size", "2")
                    collected.extend(nxt["items"])
                self.assertEqual(len(collected), first["total"])


if __name__ == "__main__":
    unittest.main()
