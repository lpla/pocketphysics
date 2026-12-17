#!/usr/bin/env python3
"""Check the real sketch browser and storage callbacks with pinned TinyXML."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from test_storage_dialogs import section


def test(source, out):
    out.mkdir()
    app = source / "arm9/source"
    tools = (app / "tobkit/tools.cpp").read_text()
    dialog = (app / "tobkit/loaddialog.cpp").read_text()
    main = (app / "main.cpp").read_text()
    xml = source / "world-save/tinyxml"
    decoder = (
        section(tools, "static const char dec64table", "\n};")
        + "\n};\n"
        + section(tools, "int b64decode(", "// base64 encode")
    )
    methods = (
        section(
            dialog,
            "void PPLoadDialog::drawPolaroid(",
            "void PPLoadDialog::loadThumbnails(",
        )
        + section(main, "void save(void)", "void showTypewriter(")
        + section(main, "void overwriteFile(void)", "void handleSaveDialogOk(")
        + section(main, "void handleLoadDialogOk(void)", "void showLoadDialog(")
    )
    fixture = Path(__file__).with_name("storage_source") / "preview_fixture.cpp"
    rendered = (
        fixture.read_text()
        .replace("// PP_DECODER", decoder)
        .replace("// PP_METHODS", methods)
    )
    path = out / "preview.cpp"
    path.write_text(rendered)
    binary = out / "preview"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O1",
            "-g",
            "-DPP_RUNTIME_FIXES",
            "-funsigned-char",
            "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all",
            "-fno-omit-frame-pointer",
            "-I" + str(xml),
            str(path),
            *[
                str(xml / name)
                for name in (
                    "tinystr.cpp",
                    "tinyxml.cpp",
                    "tinyxmlerror.cpp",
                    "tinyxmlparser.cpp",
                )
            ],
            "-o",
            str(binary),
        ],
        check=True,
    )
    data = base64.b64encode(bytes(range(256)) * 24).decode()

    def sketch(text):
        return f"<ppsketch><world/><image>{text}</image></ppsketch>"

    cases = {
        "valid": sketch(data),
        "legacy": f"<image>{data}</image>",
        "allocation": sketch(data),
        "missing-file": None,
        "malformed": "<ppsketch>",
        "no-image": "<ppsketch><world/></ppsketch>",
        "empty": sketch(""),
        "no-text": sketch("<other/>"),
        "short": sketch("AAAA"),
        "truncated": sketch(data[:-1]),
        "oversize": sketch(data + "AAAA"),
        "padding": sketch(data[:-1] + "="),
        "invalid": sketch(data[:-1] + "?"),
        "non-ascii": sketch(data[:1] + "é" + data[3:]),
        "long-name": sketch(data),
    }
    for name, payload in cases.items():
        filename = ("x" * 252 if name == "long-name" else name) + ".pp"
        if payload is not None:
            (out / filename).write_text(payload)
        subprocess.run(
            [
                str(binary.resolve()),
                filename,
                str(int(name in ("valid", "legacy", "long-name"))),
                str(int(name == "allocation")),
            ],
            cwd=out,
            check=True,
            capture_output=True,
        )
    report = dict(
        platform=platform.platform(),
        fixture_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        passed=list(cases),
    )
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Sketch previews and save/load callbacks passed {len(cases)} cases.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    test(args.source, args.out)
