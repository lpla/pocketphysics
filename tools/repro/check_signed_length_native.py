#!/usr/bin/env python3
"""Check ARM9 signed-vector matrices and their complete runtime controls."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from analyze_runtime import records as runtime_records, validate_run
from check_runtime_negative_control import check as check_negative_control
from signed_length_model import matrix, report as integer_report

PROFILES = ("runtime-modern-fixed-ds-signed", "runtime-improved-signed")
CONTROL = "runtime-improved-signed-control"


def signed_record(text, label, legacy=False):
    stream = text.replace("\r", "").replace("\n", "")
    rows = re.findall(
        r"PPSIGNED,([\w.-]+),(\d+),(\d+),([0-9a-f]{8}),([0-9a-f]{8});", stream
    )
    model = matrix("nds", legacy)
    expected = (
        label,
        str(model["cases"]),
        str(model["failures"]),
        model["actual_checksum"],
        model["reference_checksum"],
    )
    if rows != [expected]:
        raise AssertionError(
            "ARM9 signed Length/Normalize matrix differs from its oracle"
        )
    language = re.findall(r"PPSIGNEDLANG,([\w.-]+),(\d+);", stream)
    if language != [(label, "202002")]:
        raise AssertionError(
            "ARM9 signed matrix did not report the pinned C++20 language mode"
        )
    return dict(
        label=label,
        cases=78648,
        failures=int(expected[2]),
        actual_checksum=expected[3],
        reference_checksum=expected[4],
        cpp_language=202002,
    )


def log_for(out, label, iteration):
    return "".join(
        (out / "logs" / f"{label}.{iteration}.{stream}.log").read_text()
        for stream in ("stdout", "stderr")
    )


def check(out, repeats):
    rows = list(csv.DictReader((out / "results.csv").open()))
    if {(r["label"], int(r["iteration"])) for r in rows} != {
        (label, i) for label in PROFILES for i in range(1, repeats + 1)
    }:
        raise AssertionError("Missing or extra native signed runtime repetitions")
    runs = []
    for label in PROFILES:
        for iteration in range(1, repeats + 1):
            log = log_for(out, label, iteration)
            selected = [
                r
                for r in rows
                if r["label"] == label and int(r["iteration"]) == iteration
            ]
            trace_hash = validate_run(selected, runtime_records(log, label))
            runs.append(
                dict(
                    iteration=iteration,
                    log_sha256=hashlib.sha256(log.encode()).hexdigest(),
                    runtime_trace_sha256=trace_hash,
                    **signed_record(log, label),
                )
            )
    control = out / "legacy-negative-control"
    check_negative_control(control, "length")
    control_rows = list(csv.DictReader((control / "results.csv").open()))
    if {(r["label"], r["iteration"]) for r in control_rows} != {(CONTROL, "1")}:
        raise AssertionError("Incorrect native signed legacy control role")
    log = log_for(control, CONTROL, 1)
    runs.append(
        dict(
            iteration=1,
            log_sha256=hashlib.sha256(log.encode()).hexdigest(),
            **signed_record(log, CONTROL, legacy=True),
        )
    )
    result = dict(
        repetitions_per_positive_role=repeats,
        cases_per_execution=78648,
        independent_integer_oracle=integer_report(),
        runs=runs,
        scope="ARM9 Length/Normalize with fixed-point DIV/SQRT in melonDS. Original floating-estimate, corrected fixed-estimate, and deliberate legacy-threshold roles run the shared C++20 signed boundary matrix after interaction timing. Not the full fixed-point range or physical-console validation.",
    )
    (out / "signed-native.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"ARM9 signed length: {78648} cases in {2 * repeats} positive runs; legacy control fails exactly 26176, with complete runtime gates verified."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repeats", type=int, required=True)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    check(args.out, args.repeats)
