#!/usr/bin/env python3
"""Check the v0.6 angle tables and both directions of the recorded lookup swap."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from compare_runtime_bodies import compare, load

MODERN = "runtime-modern-fixed-ds"
IMPROVED = "runtime-improved"
TABLE = MODERN + "-trig"
LERP = IMPROVED + "-libnds-trig"
HISTORICAL = {
    "sin": "b16a59de78c1e8c300afef839d8480f9597c2bc0213fdf60bc7bdb7a3053cdc3",
    "cos": "299733194b421ba0ad2a75c00a353350de919432892769424fa9f00d4e90b1d5",
}
ARM9 = "0fd7bb49061be1d25dfa09dda2185c68ca61d149f76c67a93707971aab7ecb89"


def check_probe(log, arm9=None):
    text = log.read_text()
    pairs = re.findall(r"^PPANGLE,(\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+);$", text, re.M)
    rows = [tuple(map(int, row)) for row in pairs]
    records = [s for s in text.splitlines() if s.startswith("PPANGLE")]
    if (
        [r[0] for r in rows] != list(range(512))
        or len(records) != 513
        or records[-1] != "PPANGLEEND;"
    ):
        raise ValueError("Incomplete, malformed or duplicate angle records")
    if arm9 is not None and hashlib.sha256(arm9).hexdigest() != ARM9:
        raise ValueError("Expected the historical v0.6 ARM9 payload")
    result = {}
    for name, pos in (("sin", 1), ("cos", 3)):
        raw = struct.pack("<512h", *(r[pos + 1] for r in rows))
        digest = hashlib.sha256(raw).hexdigest()
        if digest != HISTORICAL[name]:
            raise ValueError(f"{name} lookup differs from the original table")
        deltas = [r[pos] - r[pos + 1] for r in rows]
        if deltas.count(-1) != 236 or deltas.count(0) != 276:
            raise ValueError(f"Unexpected {name} rounding distribution")
        item = dict(
            table_sha256=digest, equal=deltas.count(0), lower_by_one=deltas.count(-1)
        )
        if arm9 is not None:
            if arm9.count(raw) != 1:
                raise ValueError(
                    f"Missing or ambiguous {name} table in historical ARM9"
                )
            item["arm9_byte_offset"] = arm9.index(raw)
        result[name] = item
    return result


def compare_profiles(root):
    def source(name):
        return root / name / "bodies.csv"

    for label in (MODERN, IMPROVED, TABLE, LERP):
        path = source(label)
        original = load(path, label)
        if len(original) != 3528 or any(
            load(path, label, iteration=i) != original for i in (2, 3)
        ):
            raise ValueError(f"Incomplete or unstable body replay for {label}")

    results = []
    for a, b, count in (
        (MODERN, IMPROVED, 2374),
        (IMPROVED, TABLE, 0),
        (MODERN, LERP, 0),
    ):
        record = compare(source(a), source(b), a, b)
        if (
            record["only_reference"]
            or record["only_candidate"]
            or record["differing_records"] != count
        ):
            raise ValueError(f"Unexpected trajectory comparison between {a} and {b}")
        if count and record["first_differences"][0]["step"] != 26:
            raise ValueError("Unexpected first differing physics step")
        results.append(record)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument(
        "--arm9", type=Path, help="Verify original table locations in the rebuilt ARM9"
    )
    args = parser.parse_args()
    angles = check_probe(
        args.dataset / "probe/stdout.log", args.arm9.read_bytes() if args.arm9 else None
    )
    print(
        json.dumps(
            dict(angles=angles, comparisons=compare_profiles(args.dataset)), indent=2
        )
    )
