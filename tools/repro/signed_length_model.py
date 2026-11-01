#!/usr/bin/env python3
"""Integer oracle for raw 16.16 L1 sums 6552--6554 and direct normalization.

The software quotient divides with 32 fractional bits then shifts right;
the DS quotient divides with 16 fractional bits and truncates toward zero.
This model calls neither Fixed nor Box2D, and covers only this boundary matrix.
"""

import argparse
from functools import lru_cache
import json
from math import isqrt


def trunc_div(numerator, denominator):
    if not denominator:
        raise ValueError("Zero divisor is outside the boundary model")
    magnitude = abs(numerator) // abs(denominator)
    return -magnitude if (numerator < 0) != (denominator < 0) else magnitude


def length_raw(x, y, legacy=False):
    total = abs(x) + abs(y)
    if total not in (6552, 6553, 6554):
        raise ValueError("Vector is outside the bounded length model")
    if total <= (6552 if legacy else 6553):
        # Scaling by 256 makes both fixed-point squares exact. Integer square
        # root followed by scale-down equals floor(sqrt(x*x+y*y)).
        return isqrt(x * x + y * y)
    return isqrt(((x * x >> 16) + (y * y >> 16)) << 16)


def normalize_raw(component, length, division):
    if division == "nds":
        return trunc_div(component << 16, length)
    if division == "software":
        return trunc_div(component << 32, length) >> 16
    raise ValueError("Unknown fixed-point division mode")


def hash_values(state, values):
    for value in values:
        state = ((state ^ (value & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return state


@lru_cache(maxsize=None)
def matrix(division, legacy=False, signed=True):
    actual_hash = reference_hash = 2166136261
    cases = failures = 0
    signs = (-1, 1) if signed else (1,)
    for total in (6552, 6553, 6554):
        for absolute_x in range(total + 1):
            for sx in signs:
                for sy in signs:
                    x, y = sx * absolute_x, sy * (total - absolute_x)
                    actual_length = length_raw(x, y, legacy)
                    reference_length = length_raw(x, y)
                    actual = (
                        actual_length,
                        normalize_raw(x, actual_length, division),
                        normalize_raw(y, actual_length, division),
                    )
                    reference = (
                        reference_length,
                        normalize_raw(x, reference_length, division),
                        normalize_raw(y, reference_length, division),
                    )
                    actual_hash = hash_values(actual_hash, actual)
                    reference_hash = hash_values(reference_hash, reference)
                    cases += 1
                    failures += actual != reference
    return dict(
        cases=cases,
        failures=failures,
        actual_checksum=f"{actual_hash:08x}",
        reference_checksum=f"{reference_hash:08x}",
    )


def report():
    return dict(
        models={
            f"{division}-{'legacy' if legacy else 'reference'}": matrix(
                division, legacy
            )
            for division in ("software", "nds")
            for legacy in (False, True)
        },
        rounding_example=dict(
            component=-1,
            length=6552,
            software=normalize_raw(-1, 6552, "software"),
            nds=normalize_raw(-1, 6552, "nds"),
        ),
        scope="Raw L1 sums 6552--6554, 16.16 products, integer square root and direct component normalization. Not full-range Fixed arithmetic or reciprocal-multiply normalization.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(report(), indent=2))
