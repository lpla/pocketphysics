#!/usr/bin/env python3
"""Reject incomplete or unsuccessful native ownership evidence."""

import unittest

from check_world_removal_native import CASES, records


def fixture():
    return [f"PPREMOVE,role,{name},1,1234,1234;" for name in CASES] + [
        f"PPREMOVESUMMARY,role,{len(CASES)},0;"
    ]


class RemovalProtocolTests(unittest.TestCase):
    def test_wrapped_stream(self):
        log = "".join(fixture())
        wrapped = "\n".join(log[i : i + 19] for i in range(0, len(log), 19))
        self.assertEqual(records(log, "role"), records(wrapped, "role"))

    def test_case_identity_and_completeness(self):
        rows = fixture()
        for changed in (
            rows[1:],
            rows[:1] + rows,
            [rows[1], rows[0], *rows[2:]],
            [rows[0].replace("role", "other"), *rows[1:]],
        ):
            with self.subTest(changed=changed):
                with self.assertRaises(AssertionError):
                    records("".join(changed), "role")

    def test_failure_heap_and_summary(self):
        for original, replacement in (
            (",1,1234,1234;", ",0,1234,1234;"),
            (",1234,1234;", ",1234,1235;"),
            (",17,0;", ",17,1;"),
            (",17,0;", ",16,0;"),
        ):
            with self.subTest(replacement=replacement):
                with self.assertRaises(AssertionError):
                    records("".join(fixture()).replace(original, replacement), "role")
        with self.assertRaises(AssertionError):
            records("".join(fixture()[:-1]), "role")


if __name__ == "__main__":
    unittest.main()
