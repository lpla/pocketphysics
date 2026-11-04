#!/usr/bin/env python3
"""Require complete native ownership cases and their normal runtime gates."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from analyze_runtime import records as runtime_records, validate_run

LABEL = "runtime-improved-removal"
CASES = (
    "capacity-first",
    "capacity-middle",
    "capacity-last",
    "direct-pin",
    "pin-graph-first",
    "pin-graph-second",
    "pin-before-body",
    "dragged-body",
    "other-drag",
    "deferred-delete",
    "deferred-pin",
    "queue-capacity",
    "nonmember",
    "unphysical-drag",
    "deferred-direct-pin",
    "repeated-graphs",
    "destructor-graph",
)


def records(log, label):
    stream = log.replace("\r", "").replace("\n", "")
    cases = re.findall(r"PPREMOVE,([\w.-]+),([\w-]+),([01]),(\d+),(\d+);", stream)
    if [r[1] for r in cases] != list(CASES):
        raise AssertionError("Native removal cases missing, duplicated or reordered")
    if any(r[0] != label or r[2] != "1" or r[3] != r[4] for r in cases):
        raise AssertionError("Native removal failed or retained allocator bytes")
    summary = re.findall(r"PPREMOVESUMMARY,([\w.-]+),(\d+),(\d+);", stream)
    if summary != [(label, str(len(CASES)), "0")]:
        raise AssertionError("Native removal summary differs")
    return cases


def check(out, repeats):
    rows = list(csv.DictReader((out / "results.csv").open()))
    if {(r["label"], int(r["iteration"])) for r in rows} != {
        (LABEL, i) for i in range(1, repeats + 1)
    }:
        raise AssertionError("Missing or extra removal runtime repetitions")
    runs, baseline = [], None
    for i in range(1, repeats + 1):
        log = "".join(
            (out / "logs" / f"{LABEL}.{i}.{s}.log").read_text()
            for s in ("stdout", "stderr")
        )
        trace = validate_run(
            [r for r in rows if int(r["iteration"]) == i], runtime_records(log, LABEL)
        )
        cases = records(log, LABEL)
        if baseline is not None and baseline != cases:
            raise AssertionError("Native removal repetitions differ")
        baseline = cases
        runs.append(
            dict(
                iteration=i,
                log_sha256=hashlib.sha256(log.encode()).hexdigest(),
                runtime_trace_sha256=trace,
                cases=cases,
            )
        )
    report = dict(
        cases_per_execution=len(CASES),
        repetitions=repeats,
        runs=runs,
        scope="Actual fixed-point ARM9 World removal, pin graphs, dragging, deferred queues and destruction after the ordinary interaction replay in melonDS. Retained allocator usage is not a transient heap peak. No physical-console or complete GUI acceptance.",
    )
    (out / "native-removal.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"Native removal: {len(CASES)} cases in {repeats} identical runs; retained heap and runtime gates pass."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repeats", type=int, required=True)
    args = parser.parse_args()
    check(args.out, args.repeats)
