#!/usr/bin/env python3
"""Exercise the actual pen PCM preparation and BlocksDS channel calls on host."""

import argparse
from pathlib import Path
import subprocess


def part(text, begin, end):
    start = text.index(begin)
    return text[start : text.index(end, start)]


def test(source, out, compat):
    out.mkdir()
    app = source / "arm9/source"
    sample = (app / "sample.cpp").read_text()
    header = (app / "sample.h").read_text()
    main = (app / "main.cpp").read_text()
    sound = compat.read_text()
    fixture = Path(__file__).with_name("storage_source") / "pen_audio_fixture.cpp"
    bodies = [
        header[header.index("#define BASE_NOTE") : header.rindex("#endif")],
        part(sample, "Sample::Sample(void *", "Sample::Sample(const char"),
        part(sample, "Sample::~Sample()", "\n#endif"),
        part(sample, "u32 Sample::getSize", "\n#ifdef ARM9"),
        part(sample, "bool Sample::setLoop(", "\n#endif\n\nbool Sample::is16bit"),
        part(sample, "bool Sample::is16bit", "\n#ifdef ARM9"),
        part(sample, "void Sample::setLoopStartAndLength", "\n#endif"),
        part(sample, "u32 Sample::getLoopLength", "void Sample::setName"),
        part(sample, "void Sample::calcSize", "\n#ifdef ARM9"),
        part(sample, "void Sample::setFormat", "int fncompare"),
        part(sample, "void Sample::setupPingPongLoop", "\n#endif\n\n/*"),
        part(sound, "static int g_channel0", "void CommandProcessCommands"),
        part(main, "void loadSamples()", "void updateGravity()"),
    ]
    text = fixture.read_text().replace("// PP_METHODS", "\n".join(bodies))
    path = out / "pen.cpp"
    path.write_text(text)
    binary = out / "pen"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O1",
            "-g",
            "-DPP_RUNTIME_FIXES",
            "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all",
            "-fno-omit-frame-pointer",
            str(path),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([str(binary.resolve())], check=True, cwd=source / "arm9/data")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    test(
        args.source,
        args.out,
        Path(__file__).with_name("compat") / "v06_sound_compat.cpp",
    )
