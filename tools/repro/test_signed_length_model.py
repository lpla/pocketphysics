#!/usr/bin/env python3
"""Bind the integer model to established host and ARM9 division contracts."""

import unittest
from signed_length_model import length_raw, matrix, normalize_raw, trunc_div


class SignedLengthModelTests(unittest.TestCase):
    def test_signed_quotient_rounding_is_explicit(self):
        self.assertEqual(trunc_div(-11, 2), -5)
        self.assertEqual(trunc_div(11, -2), -5)
        self.assertEqual(trunc_div(-11, -2), 5)
        self.assertEqual(normalize_raw(-1, 6552, "software"), -11)
        self.assertEqual(normalize_raw(-1, 6552, "nds"), -10)

    def test_preserves_independent_positive_matrix(self):
        for division in ("software", "nds"):
            self.assertEqual(
                matrix(division, signed=False),
                dict(
                    cases=19662,
                    failures=0,
                    actual_checksum="7805b4b1",
                    reference_checksum="7805b4b1",
                ),
            )
            self.assertEqual(
                matrix(division, legacy=True, signed=False),
                dict(
                    cases=19662,
                    failures=6544,
                    actual_checksum="b2c63575",
                    reference_checksum="7805b4b1",
                ),
            )

    def test_matches_both_software_and_native_signed_modes(self):
        for division, checksum, legacy_checksum in (
            ("software", "86e2a12f", "a41ac8af"),
            ("nds", "d28443dd", "b44ec6f9"),
        ):
            self.assertEqual(
                matrix(division),
                dict(
                    cases=78648,
                    failures=0,
                    actual_checksum=checksum,
                    reference_checksum=checksum,
                ),
            )
            self.assertEqual(
                matrix(division, True),
                dict(
                    cases=78648,
                    failures=26176,
                    actual_checksum=legacy_checksum,
                    reference_checksum=checksum,
                ),
            )

    def test_rejects_out_of_scope_inputs(self):
        with self.assertRaises(ValueError):
            length_raw(0, 0)
        with self.assertRaises(ValueError):
            normalize_raw(1, 1, "unknown")
        with self.assertRaises(ValueError):
            trunc_div(1, 0)


if __name__ == "__main__":
    unittest.main()
