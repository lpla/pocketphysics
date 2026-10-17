#!/usr/bin/env python3
"""Archive complete transactional-loader cases with verified source identities."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def archive(source: Path, target: Path) -> None:
    report = json.loads((source / "results.json").read_text())
    if report["working_tree_dirty"]:
        raise AssertionError("Loader acceptance requires a clean source checkpoint")
    fixture = source / "world_load_fixture.cpp"
    if hashlib.sha256(fixture.read_bytes()).hexdigest() != report["fixture_sha256"]:
        raise AssertionError("Fixture does not match the execution manifest")
    rows = [json.loads(line) for line in (source / "cases.jsonl").read_text().splitlines()]
    counts = {"control": 0, "guarded": 0}
    names = set()
    for row in rows:
        role, case = row["role"], row["case"]
        key = (role, case["name"])
        if role not in counts or key in names:
            raise AssertionError("Unknown role or repeated case")
        names.add(key)
        counts[role] += 1
        if role == "guarded":
            passed = (
                row["exit_status"] == 0
                and not row["stderr"]
                and "WORLD_LOAD_PASS" in row["stdout"]
            )
        elif "diagnostics" in case:
            passed = (
                row["exit_status"] != 0
                and "World::load" in row["stderr"]
                and any(value in row["stderr"] for value in case["diagnostics"])
            )
        else:
            passed = (
                row["exit_status"] != 0
                and "WORLD_LOAD_FAILURE " + case["marker"] in row["stdout"]
            )
        if not passed:
            raise AssertionError(f"Unexpected result: {role}/{case['name']}")
    if counts != {"control": report["controls"], "guarded": report["guarded_cases"]}:
        raise AssertionError("Incomplete loader matrix")
    for role in counts:
        for name, expected in report["source_hashes"][role].items():
            actual = hashlib.sha256((source / (role + "-app") / name).read_bytes()).hexdigest()
            if actual != expected:
                raise AssertionError(f"Application source changed: {role}/{name}")
    target.mkdir(parents=True)
    for name in (
        "results.json",
        "cases.jsonl",
        "world_load_fixture.cpp",
        "dependencies.compile.log",
        "control.compile.log",
        "guarded.compile.log",
    ):
        shutil.copy2(source / name, target / name)
    print(f"Archived {counts['guarded']} loader cases and {counts['control']} specific controls: {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    archive(args.source, args.target)
