#!/usr/bin/env python3
"""Require native loader cases in both FAT readback and emulator debug output."""

import argparse
import hashlib
import json
import re
from pathlib import Path

CASES = (
    "missing",
    "damaged",
    "empty",
    "id50",
    "saved-pin",
    "forward-pin",
    "invalid-id",
    "invalid-radius",
    "outside",
    "gravity",
    "dangling-pin",
    "open-line",
    "closed-polygon",
    "crossing",
    "capacity",
)
GRAVITY_CASES = (*CASES[:-1], "custom-gravity", CASES[-1])
PATTERN = re.compile(r"PPLOAD,([\w.-]+),([\w-]+),([01]),(\d+);")
SUMMARY = re.compile(r"PPLOADSUMMARY,([\w.-]+),(\d+),(\d+),(\d+),(\d+),(\d+);")


def records(
    text,
    label,
    require_closed=False,
    require_polygon_guard=False,
    require_gravity_roundtrip=False,
):
    text = text.replace("\r", "").replace("\n", "")
    if require_closed:
        closed = re.findall(r"PPLOADCLOSED,([\w.-]+),(-?\d+);", text)
        if closed != [(label, "0")]:
            raise AssertionError("Native loader log did not close successfully")
    rows, summary = PATTERN.findall(text), SUMMARY.findall(text)
    cases = GRAVITY_CASES if require_gravity_roundtrip else CASES
    if [r[1] for r in rows] != list(cases) or len(summary) != 1:
        raise AssertionError("Native loader cases missing, duplicated, or reordered")
    if any(r[0] != label or r[2] != "1" for r in rows) or summary[0][0] != label:
        raise AssertionError("Native loader case failed or belongs to another binary")
    count, failures, before, after, retained_max = map(int, summary[0][1:])
    if count != len(cases) or failures or before != after:
        raise AssertionError("Native loader summary failed or retained heap changed")
    if retained_max != max([before, after, *[int(r[3]) for r in rows]]):
        raise AssertionError("Retained heap observation does not match cases")
    if any(int(r[3]) != before for r in rows):
        raise AssertionError("Native loader case retained allocator bytes")
    result = dict(cases=rows, summary=summary[0])
    if require_polygon_guard:
        polygon = re.findall(
            r"PPLOADPOLYGON,([\w.-]+),(\d+),(\d+),([0-9a-f]{8});", text
        )
        if polygon != [(label, "16", "0", "722c5bcb")]:
            raise AssertionError("Compiled polygon guard API matrix did not pass")
        result["polygon_api"] = polygon[0]
    return result


def check(
    out, label, repeats, require_polygon_guard=False, require_gravity_roundtrip=False
):
    manifests, baseline = [], None
    for iteration in range(1, repeats + 1):
        run = out / "runs" / f"{label}.{iteration}"
        payload = (run / "fat-runtime.log").read_bytes()
        fat = records(
            payload.decode("ascii"),
            label,
            require_polygon_guard=require_polygon_guard,
            require_gravity_roundtrip=require_gravity_roundtrip,
        )
        debug = "".join(
            (out / "logs" / f"{label}.{iteration}.{stream}.log").read_text()
            for stream in ("stdout", "stderr")
        )
        if fat != records(
            debug,
            label,
            require_closed=True,
            require_polygon_guard=require_polygon_guard,
            require_gravity_roundtrip=require_gravity_roundtrip,
        ):
            raise AssertionError("FAT and debug loader records differ")
        if baseline is not None and fat != baseline:
            raise AssertionError("Native loader repetitions differ")
        baseline = fat
        manifests.append(
            dict(
                iteration=iteration,
                payload_sha256=hashlib.sha256(payload).hexdigest(),
                **fat,
            )
        )
    if not manifests:
        raise AssertionError("No native loader repetitions")
    report = dict(
        label=label,
        repetitions=repeats,
        cases_per_repetition=len(baseline["cases"]),
        polygon_api_required=require_polygon_guard,
        runs=manifests,
        scope="Actual fixed-point ARM9 World::load/save/reset/step through emulated DLDI/FAT, after the interaction replay. No GUI dialogs, allocation-failure injection, transient heap high-water, or physical-console validation.",
    )
    if require_gravity_roundtrip:
        report["gravity_roundtrip_required"] = True
    (out / "native-loader.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"Native loader: {report['cases_per_repetition']} cases in {repeats} identical FAT/debug repetitions; retained heap unchanged."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--label", default="runtime-improved-world-load")
    parser.add_argument("--repeats", required=True, type=int)
    parser.add_argument("--require-polygon-guard", action="store_true")
    parser.add_argument("--require-gravity-roundtrip", action="store_true")
    args = parser.parse_args()
    check(
        args.out,
        args.label,
        args.repeats,
        args.require_polygon_guard,
        args.require_gravity_roundtrip,
    )
