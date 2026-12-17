#!/usr/bin/env python3
"""Verify the recorded lookup swap and reject ambiguous or corrupted probes."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_angle_trajectory import check_probe, compare_profiles

DATA = Path(__file__).resolve().parents[2] / "research/results/angle-trajectory"


class AngleTests(unittest.TestCase):
    def test_rounding(self):
        record = check_probe(DATA / "probe/stdout.log")
        self.assertEqual(record["sin"]["lower_by_one"], 236)
        self.assertEqual(record["cos"]["lower_by_one"], 236)

    def test_reject_corruption(self):
        text = (DATA / "probe/stdout.log").read_text()
        with TemporaryDirectory() as output:
            path = Path(output) / "stdout.log"
            for bad in (
                text.replace("PPANGLEEND;", ""),
                text.replace("PPANGLE,1,", "PPANGLE,0,"),
                text.replace("PPANGLE,1,50,50,", "PPANGLE,1,50,49,"),
                text.replace("PPANGLE,1,50,50,", "PPANGLE,1,51,50,"),
            ):
                with self.subTest(), self.assertRaises(ValueError):
                    path.write_text(bad)
                    check_probe(path)

    def test_reciprocal_swap(self):
        self.assertEqual(
            [x["differing_records"] for x in compare_profiles(DATA)],
            [2374, 0, 0],
        )


if __name__ == "__main__":
    unittest.main()
