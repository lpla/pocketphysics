#!/usr/bin/env python3
"""Fail-closed controls for native signed-matrix records."""

import unittest
from check_signed_length_native import signed_record


def fixture(legacy=False):
    return (
        "PPSIGNED,specimen,78648,"
        + ("26176,b44ec6f9" if legacy else "0,d28443dd")
        + ",d28443dd;PPSIGNEDLANG,specimen,202002;"
    )


class SignedNativeTests(unittest.TestCase):
    def test_corrected_and_specific_legacy_records(self):
        for legacy in (False, True):
            text = fixture(legacy)
            wrapped = "\n".join(text[i : i + 13] for i in range(0, len(text), 13))
            self.assertEqual(
                signed_record(text, "specimen", legacy),
                signed_record(wrapped, "specimen", legacy),
            )

    def test_rejects_missing_duplicate_wrong_oracle_or_language(self):
        for text in (
            "",
            fixture() + fixture(),
            fixture().replace("78648", "78647"),
            fixture().replace(",0,", ",1,"),
            fixture().replace("d28443dd", "00000000"),
            fixture().replace("d28443dd", "86e2a12f"),
            fixture().replace("202002", "201703"),
            fixture().replace("specimen", "other"),
            fixture().split("PPSIGNEDLANG")[0],
            fixture(True),
        ):
            with self.subTest(text=text):
                with self.assertRaises(AssertionError):
                    signed_record(text, "specimen")

    def test_legacy_requires_its_specific_mismatch(self):
        for text in (
            fixture(),
            fixture(True).replace("26176", "1"),
            fixture(True).replace("b44ec6f9", "00000000"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(AssertionError):
                    signed_record(text, "specimen", legacy=True)


if __name__ == "__main__":
    unittest.main()
