#!/usr/bin/env python3
"""Test real World removal, pin ownership and deferred work with sanitizers."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from check_world_removal_native import CASES
from test_world_load import APP_FILES, APP_HEADERS, run_command

ROOT = Path(__file__).resolve().parents[2]
CONTROL = "8dd4667aa77964ba652667628b59406453293c27"


def control_source(out):
    source, scripts = out / "control-source", out / "control-tools"
    source.mkdir()
    scripts.mkdir()
    for revision, paths, destination in (
        ("e9b621e", [], source),
        (CONTROL, ["tools/repro"], scripts),
    ):
        subprocess.run(
            ["tar", "-x", "-C", str(destination)],
            input=subprocess.check_output(
                ["git", "archive", revision, *paths], cwd=ROOT
            ),
            check=True,
        )
    for name in ("PPBoundaryListener.h", "PPBoundaryListener.cpp"):
        (source / "arm9/source" / name).write_bytes(
            subprocess.check_output(
                ["git", "show", "3e538e0:arm9/source/" + name], cwd=ROOT
            )
        )
    run_command(
        [sys.executable, str(scripts / "tools/repro/patch_v06_source.py"), str(source)],
        out / "control-transform.log",
    )
    return source


def test(source, prepared, out):
    source, prepared, out = source.resolve(), prepared.resolve(), out.resolve()
    out.mkdir(parents=True)
    loader = json.loads((prepared / "results.json").read_text())
    # Reuse the real, sanitized dependencies built by the preceding loader test.
    command = loader["commands"][0]
    flags = command[: command.index("-c")]
    objects = sorted((prepared / "objects").glob("*.o"))
    assert objects
    fixture = ROOT / "tools/repro/storage_source/world_removal_fixture.cpp"
    matrix = ROOT / "tools/repro/runtime_source/pp_world_removal_validation.h"
    cases = []
    commands = []
    sources = {}
    environment = dict(os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    if platform.system() == "Linux":
        environment["ASAN_OPTIONS"] = "detect_leaks=1"
    for role, tree in (("control", control_source(out)), ("selected", source)):
        app = out / (role + "-app")
        shutil.copytree(tree / "arm9/source", app)
        world = app / "world.cpp"
        world.write_text(
            world.read_text()
            .replace("pinning %x to bg", "pinning %p to bg")
            .replace("pinning %x to %x", "pinning %p to %p")
            .replace("(uint)body1", "(void*)body1")
            .replace("(uint)body2", "(void*)body2")
        )
        sources[role] = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in app.iterdir()
            if p.name in (*APP_FILES, *APP_HEADERS)
        }
        executable = out / role
        commands.append(
            run_command(
                [
                    *flags,
                    "-I" + str(app),
                    "-I" + str(matrix.parent),
                    *(str(app / name) for name in APP_FILES),
                    str(fixture),
                    *map(str, objects),
                    "-o",
                    str(executable),
                ],
                out / (role + ".compile.log"),
            )
        )
        controls = {
            0: ("index 50 out of bounds", "World::remove"),
            7: ("null pointer", "PPDestructionListener::SayGoodbye"),
            9: ("heap-use-after-free", "World::makeUnphysical"),
        }
        for index in controls if role == "control" else range(len(CASES)):
            result = subprocess.run(
                [str(executable), str(index)],
                env=environment,
                text=True,
                capture_output=True,
            )
            cases.append(
                dict(
                    role=role,
                    index=index,
                    exit_status=result.returncode,
                    stdout=result.stdout,
                    stderr=result.stderr,
                )
            )
            (out / "cases.jsonl").write_text(
                "".join(json.dumps(c) + "\n" for c in cases)
            )
            valid = (
                result.returncode != 0
                and all(s in result.stderr for s in controls[index])
                if role == "control"
                else result.returncode == 0
                and not result.stderr
                and result.stdout.rstrip().endswith(f"PPREMOVE,host,{CASES[index]},1;")
            )
            if not valid:
                raise AssertionError(
                    f"Unexpected removal {role}/{index}; see {out}/cases.jsonl"
                )
    metadata = dict(
        git_commit=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        working_tree_dirty=bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)
        ),
        control_source_revision=subprocess.check_output(
            ["git", "rev-parse", CONTROL], cwd=ROOT, text=True
        ).strip(),
        platform=platform.platform(),
        compiler=subprocess.check_output(["c++", "--version"], text=True),
        commands=commands,
        sources=sources,
        input_sha256={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (fixture, matrix)
        },
        dependency_hashes=loader["dependency_hashes"],
        host_adaptations=loader["host_adaptations"][:3],
        linux_leak_detection=platform.system() == "Linux",
        selected_cases=len(CASES),
        controls=3,
        scope="Actual application methods and floating-point Box2D/TinyXML. Shared host/native case matrix; host sanitizers do not establish target fixed-point or physical-console acceptance.",
    )
    (out / "results.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print("World removal: 17 ownership cases and three specific controls passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("prepared_loader", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    test(args.source, args.prepared_loader, args.out)
