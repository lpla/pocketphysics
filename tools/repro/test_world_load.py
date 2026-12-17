#!/usr/bin/env python3
"""Exercise the actual world loader, real Box2D/TinyXML, and transactional ownership."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTROL = "2a2492b0f31bb4aba5b05529b7fb022a2d358522"
APP_FILES = (
    "world.cpp",
    "thing.cpp",
    "Circle.cpp",
    "Pin.cpp",
    "polygon.cpp",
    "PPBoundaryListener.cpp",
    "PPDestructionListener.cpp",
)
APP_HEADERS = (
    "world.h",
    "thing.h",
    "Circle.h",
    "Pin.h",
    "polygon.h",
    "tools.h",
    "PPBoundaryListener.h",
    "PPDestructionListener.h",
    "pp_sketch_input.h",
    "pp_world_load.inc",
    "pp_save_file.inc",
)
HOST_NDS = """#pragma once
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
typedef std::uint32_t u32;
typedef std::uint16_t u16;
typedef std::uint8_t u8;
typedef std::int32_t s32;
struct HostFirmware { unsigned short name[10]; };
extern HostFirmware *PersonalData;
inline int nds_sqrt64(long long value) { return int(std::sqrt(static_cast<long double>(value))); }
"""


def archived_source(out):
    source, scripts = out / "control-source", out / "control-scripts"
    source.mkdir()
    scripts.mkdir()
    subprocess.run(
        ["tar", "-x", "-C", str(source)],
        check=True,
        input=subprocess.check_output(["git", "archive", "e9b621e"], cwd=ROOT),
    )
    for name in ("PPBoundaryListener.h", "PPBoundaryListener.cpp"):
        (source / "arm9/source" / name).write_bytes(
            subprocess.check_output(
                ["git", "show", "3e538e0:arm9/source/" + name], cwd=ROOT
            )
        )
    for name in ("patch_v06_source.py", "patch_storage_source.py"):
        (scripts / name).write_bytes(
            subprocess.check_output(
                ["git", "show", CONTROL + ":tools/repro/" + name], cwd=ROOT
            )
        )
    subprocess.run(
        [sys.executable, str(scripts / "patch_v06_source.py"), str(source)], check=True
    )
    return source


def run_command(command, log, cwd=None):
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    log.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise AssertionError(f"Command failed; see {log}")
    return command


def host_box2d(source, out):
    """Preserve allocator alignment when compiling 32-bit DS code on 64-bit hosts."""
    destination = out / "host-box2d"
    shutil.copytree(source, destination)
    edits = {
        "b2Settings.cpp": [
            ("#include <cstdlib>", "#include <cstdlib>\n#include <cstddef>"),
            ("size += 4;", "size += alignof(std::max_align_t);"),
            ("return bytes + 4;", "return bytes + alignof(std::max_align_t);"),
            ("bytes -= 4;", "bytes -= alignof(std::max_align_t);"),
        ],
        "b2StackAllocator.h": [
            ('#include "b2Settings.h"', '#include "b2Settings.h"\n#include <cstddef>'),
            (
                "char m_data[b2_stackSize];",
                "alignas(std::max_align_t) char m_data[b2_stackSize];",
            ),
        ],
        "b2StackAllocator.cpp": [
            (
                "void* b2StackAllocator::Allocate(int32 size)\n{",
                "void* b2StackAllocator::Allocate(int32 size)\n{\n"
                "\tsize = (size + alignof(std::max_align_t)-1) & ~(alignof(std::max_align_t)-1);",
            )
        ],
    }
    for name, replacements in edits.items():
        file = destination / "Source/Common" / name
        text = file.read_text()
        for old, new in replacements:
            if text.count(old) != 1:
                raise AssertionError(f"Allocator adaptation drift: {name}/{old}")
            text = text.replace(old, new)
        file.write_text(text)
    return destination


def circle(index=1, kind="dynamic", extra='rotation="0"'):
    return f'<circle id="{index}" type="{kind}" x="100" y="100" radius="7" {extra}/>'


def pin(first=1, second=0, extra=""):
    return (
        f'<pin x="100" y="100" {extra}><pinned_thing id="{first}"/>'
        f'<pinned_thing id="{second}"/></pin>'
    )


def sketch(contents, wrapped=True, gravity='gravity_x="2" gravity_y="0"'):
    world = f"<world {gravity}>{contents}</world>"
    return f"<ppsketch>{world}</ppsketch>" if wrapped else world


def case_matrix():
    cases = []
    for directory in ("legacy", "data", "both"):
        for wrapped in (False, True):
            for count in (0, 1, 2, 49, 50):
                cases.append(
                    dict(
                        name=f"bodies-{count}-{wrapped}-{directory}",
                        directory=directory,
                        xml=sketch(
                            "".join(circle(i + 1) for i in range(count)), wrapped
                        ),
                        expected=True,
                        count=count,
                    )
                )
            for order in ("first", "middle", "last"):
                for background in (True, False):
                    body = [circle(1), circle(50, "solid")]
                    body.insert(
                        {"first": 0, "middle": 1, "last": 2}[order],
                        pin(1, 0 if background else 50),
                    )
                    cases.append(
                        dict(
                            name=f"pin-{order}-{background}-{wrapped}-{directory}",
                            directory=directory,
                            xml=sketch("".join(body), wrapped),
                            expected=True,
                            count=3,
                        )
                    )
    for kind in ("solid", "static", "dynamic"):
        cases.append(
            dict(
                name="type-" + kind,
                xml=sketch(circle(kind=kind, extra="")),
                expected=True,
                count=1,
            )
        )
    cases.append(
        dict(
            name="nondefault-transform-gravity",
            xml=sketch(
                circle(extra='rotation="-0.25"').replace('x="100"', 'x="130"'),
                gravity='gravity_x="-2.5" gravity_y="0.5"',
            ),
            expected=True,
            count=1,
        )
    )
    cases.append(
        dict(
            name="default-gravity",
            xml=sketch(circle(extra=""), gravity=""),
            expected=True,
            count=1,
        )
    )
    cases.append(
        dict(
            name="precise-custom-gravity",
            xml=sketch(
                "",
                gravity='gravity_x="-257.000030517578125" gravity_y="129.0000152587890625"',
            ),
            expected=True,
            count=0,
        )
    )
    for closed, vertices in (
        (0, [(0, 0), (30, 0)]),
        (1, [(0, 0), (30, 0), (30, 30), (0, 30)]),
    ):
        poly = f'<polygon id="1" type="dynamic" x="100" y="100" closed="{closed}">'
        poly += (
            "".join(f'<vertex x="{x}" y="{y}"/>' for x, y in vertices) + "</polygon>"
        )
        cases.append(
            dict(name=f"polygon-{closed}", xml=sketch(poly), expected=True, count=1)
        )
    invalid = {
        "missing": None,
        "empty-file": "",
        "damaged": "<ppsketch><world>",
        "missing-world": "<ppsketch/>",
        "duplicate-world": "<ppsketch><world/><world/></ppsketch>",
        "unknown-shape": sketch('<triangle x="0" y="0" id="1" type="dynamic"/>'),
        "missing-type": sketch(circle().replace('type="dynamic"', "")),
        "unknown-type": sketch(circle(kind="unknown")),
        "missing-x": sketch(circle().replace('x="100"', "")),
        "invalid-coordinate": sketch(circle().replace('x="100"', 'x="100junk"')),
        "integer-overflow": sketch(circle().replace('x="100"', 'x="2147483648"')),
        "coordinate-range": sketch(circle().replace('x="100"', 'x="16384"')),
        "nan-rotation": sketch(circle(extra='rotation="nan"')),
        "infinite-gravity": sketch(circle(), gravity='gravity_x="inf"'),
        "radius-zero": sketch(circle().replace('radius="7"', 'radius="0"')),
        "radius-negative": sketch(circle().replace('radius="7"', 'radius="-1"')),
        "radius-huge": sketch(circle().replace('radius="7"', 'radius="32768"')),
        "outside-world-body": sketch(circle().replace('x="100"', 'x="16000"')),
        "outside-world-second-body": sketch(
            circle() + circle(2).replace('x="100"', 'x="16000"')
        ),
        "duplicate-id": sketch(circle() + circle()),
        "zero-id": sketch(circle(0)),
        "negative-id": sketch(circle(-1)),
        "large-id": sketch(circle(51)),
        "too-many": sketch("".join(circle(i + 1) for i in range(51))),
        "pin-only": sketch(pin()),
        "missing-endpoint": sketch(circle() + pin(1, 2)),
        "same-endpoint": sketch(circle() + pin(1, 1)),
        "first-background": sketch(circle() + pin(0, 1)),
        "negative-endpoint": sketch(circle() + pin(1, -1)),
        "oversized-endpoint": sketch(circle() + pin(1, 51)),
        "pin-as-endpoint": sketch(circle() + pin(1, 2) + pin()),
        "one-endpoint": sketch(
            circle() + '<pin x="0" y="0"><pinned_thing id="1"/></pin>'
        ),
        "extra-endpoint": sketch(
            circle() + pin().replace("</pin>", '<pinned_thing id="0"/></pin>')
        ),
        "bad-endpoint-tag": sketch(circle() + pin().replace("pinned_thing", "other")),
    }
    for name, text in invalid.items():
        for directory in ("legacy", "data", "both"):
            cases.append(
                dict(
                    name=name + "-" + directory,
                    directory=directory,
                    xml=text,
                    expected=False,
                    count=2,
                )
            )
    for count in (1, 2, 3):
        cases.append(
            dict(
                name=f"allocation-{count}",
                xml=sketch(circle() + circle(2) + pin(1, 2)),
                expected=False,
                count=2,
                allocation=count,
            )
        )
    for text, label in (
        ("", "none"),
        ('<vertex x="0" y="0"/>', "one"),
        ('<vertex x="0" y="0"/><vertex x="0" y="0"/>', "duplicate"),
        (
            '<vertex x="0" y="0"/><vertex x="1" y="1"/><vertex x="2" y="2"/>',
            "zero-area",
        ),
        (
            '<vertex x="0" y="0"/><vertex x="30" y="30"/><vertex x="0" y="30"/><vertex x="30" y="0"/>',
            "crossing",
        ),
    ):
        cases.append(
            dict(
                name="polygon-" + label,
                xml=sketch(
                    '<polygon id="1" type="dynamic" x="0" y="0" closed="1">'
                    + text
                    + "</polygon>"
                ),
                expected=False,
                count=2,
            )
        )
    return cases


def test(args):
    out = args.out.resolve()
    out.mkdir(parents=True)
    stubs = out / "stubs"
    stubs.mkdir()
    (stubs / "host_nds.h").write_text(HOST_NDS)
    (stubs / "fat.h").write_text(
        "// No FAT calls are used by the compiled translation units.\n"
    )
    fixture = out / "world_load_fixture.cpp"
    shutil.copy2(ROOT / "tools/repro/storage_source/world_load_fixture.cpp", fixture)
    box = host_box2d(args.box2d, out)
    dependencies = [
        *sorted((box / "Source").rglob("*.cpp")),
        *(args.convex / name for name in ("b2Polygon.cpp", "b2Triangle.cpp")),
        *(
            args.tinyxml / name
            for name in (
                "tinystr.cpp",
                "tinyxml.cpp",
                "tinyxmlerror.cpp",
                "tinyxmlparser.cpp",
            )
        ),
    ]
    flags = [
        "c++",
        "-std=c++20",
        "-O1",
        "-g",
        "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all",
        "-fno-omit-frame-pointer",
        "-Wno-write-strings",
        "-DPP_RUNTIME_FIXES",
        "-DPP_POLYGON_VALIDATION_GUARD",
        "-include",
        str(stubs / "host_nds.h"),
        *[
            "-I" + str(p.resolve())
            for p in (
                stubs,
                box / "Include",
                box / "Source",
                box / "Source/Common",
                args.convex,
                args.tinyxml,
            )
        ],
    ]
    objects = out / "objects"
    objects.mkdir()
    commands = [
        run_command(
            [*flags, "-c", *map(lambda p: str(p.resolve()), dependencies)],
            out / "dependencies.compile.log",
            objects,
        )
    ]
    dependency_objects = list(map(str, sorted(objects.glob("*.o"))))
    records = []
    sources = {}
    matrix = case_matrix()
    for role, source in (("control", archived_source(out)), ("guarded", args.source)):
        app = out / (role + "-app")
        shutil.copytree(source / "arm9/source", app)
        world = app / "world.cpp"
        # Only debug pointer printing requires an adaptation on 64-bit hosts.
        original = world.read_text()
        world.write_text(
            original.replace("pinning %x to bg", "pinning %p to bg")
            .replace("pinning %x to %x", "pinning %p to %p")
            .replace("(uint)body1", "(void*)body1")
            .replace("(uint)body2", "(void*)body2")
        )
        sources[role] = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in app.iterdir()
            if p.is_file() and (p.name in APP_FILES or p.name in APP_HEADERS)
        }
        executable = out / role
        role_flags = ["-DPP_LOAD_CONTROL"] if role == "control" else []
        commands.append(
            run_command(
                [
                    *flags,
                    *role_flags,
                    "-I" + str(app),
                    *(str(app / name) for name in APP_FILES),
                    str(fixture),
                    *dependency_objects,
                    "-o",
                    str(executable),
                ],
                out / (role + ".compile.log"),
            )
        )
        if role == "control":
            runs = [
                dict(
                    name="missing-preservation",
                    xml=None,
                    expected=False,
                    count=2,
                    marker="failed-load-preservation",
                ),
                dict(
                    name="saved-pin",
                    xml=sketch(circle() + pin()),
                    expected=True,
                    count=2,
                    diagnostics=[
                        "AddressSanitizer: SEGV",
                        "null pointer passed as argument 1",
                    ],
                ),
                dict(
                    name="maximum-id",
                    xml=sketch(circle(50)),
                    expected=True,
                    count=1,
                    diagnostics=[
                        "AddressSanitizer: heap-buffer-overflow",
                        "insufficient space for an object of type 'struct Thing *'",
                    ],
                ),
            ]
        else:
            runs = matrix
        for case in runs:
            with tempfile.TemporaryDirectory() as temporary:
                directory = case.get("directory", "data")
                run = Path(temporary)
                for name in (
                    ["pocketphysics/sketches"]
                    if directory == "legacy"
                    else ["data/pocketphysics/sketches"]
                    if directory == "data"
                    else ["pocketphysics/sketches", "data/pocketphysics/sketches"]
                ):
                    (run / name).mkdir(parents=True)
                target = (
                    run
                    / (
                        "pocketphysics/sketches"
                        if directory == "legacy"
                        else "data/pocketphysics/sketches"
                    )
                    / "scene.pp"
                )
                if case["xml"] is not None:
                    target.write_text(case["xml"])
                environment = dict(
                    os.environ, UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1"
                )
                if platform.system() == "Linux":
                    environment["ASAN_OPTIONS"] = "detect_leaks=1"
                result = subprocess.run(
                    [
                        str(executable),
                        "scene.pp",
                        str(int(case["expected"])),
                        str(case["count"]),
                        str(case.get("allocation", 0)),
                        "3",
                    ],
                    cwd=temporary,
                    env=environment,
                    text=True,
                    capture_output=True,
                )
            record = dict(
                role=role,
                case=case,
                exit_status=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
            )
            records.append(record)
            (out / "cases.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in records)
            )
            if role == "control":
                valid = result.returncode != 0 and (
                    (
                        any(d in result.stderr for d in case["diagnostics"])
                        and "World::load" in result.stderr
                    )
                    if "diagnostics" in case
                    else case["diagnostic"] in result.stderr
                    if "diagnostic" in case
                    else "WORLD_LOAD_FAILURE " + case["marker"] in result.stdout
                )
            else:
                valid = (
                    result.returncode == 0
                    and not result.stderr
                    and "WORLD_LOAD_PASS" in result.stdout
                )
            if not valid:
                raise AssertionError(
                    f"Unexpected {role}/{case['name']}; see cases.jsonl"
                )
    metadata = dict(
        control_source_revision=CONTROL,
        git_commit=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        working_tree_dirty=bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)
        ),
        platform=platform.platform(),
        compiler=subprocess.check_output(["c++", "--version"], text=True),
        commands=commands,
        source_hashes=sources,
        fixture_sha256=hashlib.sha256(fixture.read_bytes()).hexdigest(),
        dependency_hashes={
            label + "/" + str(file.relative_to(directory)): hashlib.sha256(
                file.read_bytes()
            ).hexdigest()
            for label, directory in (
                ("box2d-host", box),
                ("convex", args.convex),
                ("tinyxml", args.tinyxml),
            )
            for file in sorted(directory.rglob("*"))
            if file.is_file() and file.suffix in (".h", ".cpp")
        },
        host_adaptations=[
            "Pointer debug formats use %p and void pointers.",
            "Box2D allocation headers, stack alignment and stack allocation sizes use max_align_t on 64-bit hosts.",
            "Private fields are observable by the fixture; firmware and integer-sqrt declarations are supplied.",
            "Controls seed two circles; guarded cases also seed a pin, active mouse joint and deferred boundary callback.",
        ],
        linux_leak_detection=platform.system() == "Linux",
        guarded_cases=len(matrix),
        controls=3,
        scope="Actual application translation units with real floating-point Box2D and TinyXML, POSIX files, firmware/sqrt declarations, private ownership observation, debug pointer formats and host allocator alignment. No GUI, native fixed-point, DLDI, or physical hardware evidence.",
    )
    (out / "results.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(
        f"World XML load: {len(matrix)} guarded cases and three specific controls passed."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--box2d", required=True, type=Path)
    parser.add_argument("--convex", required=True, type=Path)
    parser.add_argument("--tinyxml", required=True, type=Path)
    test(parser.parse_args())
