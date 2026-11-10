#!/usr/bin/env python3
"""Regression controls for the native loader acceptance protocol."""

import copy
import unittest
from check_world_load_native import CASES, records


def fixture():
    return [f"PPLOAD,specimen,{name},1,1234;" for name in CASES] + [
        f"PPLOADSUMMARY,specimen,{len(CASES)},0,1234,1234,1234;"
    ]


class NativeLoadTests(unittest.TestCase):
    def test_requires_compiled_polygon_guard_cases(self):
        data = "".join(fixture())
        marker = "PPLOADPOLYGON,specimen,16,0,722c5bcb;"
        result = records(data + marker, "specimen", require_polygon_guard=True)
        self.assertEqual(result["polygon_api"], ("specimen", "16", "0", "722c5bcb"))
        for ending in (
            "",
            marker + marker,
            marker.replace(",16,", ",15,"),
            marker.replace(",0,", ",1,"),
            marker.replace("722c5bcb", "00000000"),
        ):
            with self.subTest(ending=ending):
                with self.assertRaises(AssertionError):
                    records(data + ending, "specimen", require_polygon_guard=True)

    def test_requires_successful_close(self):
        data = "".join(fixture())
        for ending in ("", "PPLOADCLOSED,specimen,-1;", "PPLOADCLOSED,other,0;"):
            with self.subTest(ending=ending):
                with self.assertRaises(AssertionError):
                    records(data + ending, "specimen", require_closed=True)
        records(data + "PPLOADCLOSED,specimen,0;", "specimen", require_closed=True)

    def test_current_runs_require_custom_gravity(self):
        rows = fixture()
        with self.assertRaises(AssertionError):
            records("".join(rows), "specimen", require_gravity_roundtrip=True)
        rows.insert(-2, "PPLOAD,specimen,custom-gravity,1,1234;")
        rows[-1] = f"PPLOADSUMMARY,specimen,{len(CASES) + 1},0,1234,1234,1234;"
        records("".join(rows), "specimen", require_gravity_roundtrip=True)

    def test_wrapped_complete(self):
        data = "".join(fixture())
        wrapped = "\n".join(data[i : i + 19] for i in range(0, len(data), 19))
        self.assertEqual(records(data, "specimen"), records(wrapped, "specimen"))

    def test_rejects_incomplete_or_false_acceptance(self):
        for mode in (
            "missing",
            "duplicate",
            "reordered",
            "failed",
            "label",
            "summary",
            "heap",
            "retained",
            "maximum",
        ):
            with self.subTest(mode=mode):
                rows = copy.copy(fixture())
                if mode == "missing":
                    rows.pop(0)
                elif mode == "duplicate":
                    rows.insert(0, rows[0])
                elif mode == "reordered":
                    rows[0], rows[1] = rows[1], rows[0]
                elif mode == "failed":
                    rows[0] = rows[0].replace(",1,1234", ",0,1234")
                elif mode == "label":
                    rows[0] = rows[0].replace("specimen", "other")
                elif mode == "summary":
                    rows.pop()
                elif mode == "heap":
                    rows[-1] = rows[-1].replace(",1234,1234,1234", ",1234,1235,1235")
                elif mode == "retained":
                    rows[0] = rows[0].replace(",1,1234", ",1,1235")
                elif mode == "maximum":
                    rows[-1] = rows[-1].replace(",1234;", ",1235;")
                with self.assertRaises(AssertionError):
                    records("".join(rows), "specimen")


if __name__ == "__main__":
    unittest.main()
