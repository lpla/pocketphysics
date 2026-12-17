"""Locate source/object disagreements without rewriting generated code."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, '/workspace/tools/repro' if Path('/workspace/tools/repro').exists()
                else str(Path(__file__).resolve().parents[3] / 'tools/repro'))
from verify_recovered_objects import HEADER, SECTION, SYMBOL, object_identity


def functions(path):
    data = path.read_bytes()
    header = HEADER.unpack_from(data)
    sections = [SECTION.unpack_from(data, header[6] + index * header[11])
                for index in range(header[12])]
    result = {}
    for table in sections:
        if table[1] != 2:
            continue
        strings = sections[table[6]]
        names = data[strings[4]:strings[4] + strings[5]]
        for name, value, size, info, other, index in SYMBOL.iter_unpack(
                data[table[4]:table[4] + table[5]]):
            if info & 15 != 2 or not 0 < index < len(sections):
                continue
            name = names[name:names.index(b'\0', name)].decode()
            section = sections[index]
            offset = (value & ~1) - section[3]
            result[name] = (offset, size, data[section[4] + offset:section[4] + offset + size])
    return result


def section_contents(path):
    data = path.read_bytes()
    header = HEADER.unpack_from(data)
    sections = [SECTION.unpack_from(data, header[6] + index * header[11])
                for index in range(header[12])]
    strings = sections[header[13]]
    names = data[strings[4]:strings[4] + strings[5]]
    return {names[s[0]:names.index(b'\0', s[0])].decode(): data[s[4]:s[4] + s[5]]
            for s in sections if s[1] != 8}


if __name__ == '__main__':
    reference, candidate = map(Path, sys.argv[1:])
    expected, actual = functions(reference), functions(candidate)
    print('full identity:', object_identity(reference) == object_identity(candidate))
    for name, (offset, size, payload) in expected.items():
        if name not in actual:
            print(name, 'missing')
            continue
        new_offset, new_size, new_payload = actual[name]
        differences = sum(a != b for a, b in zip(payload, new_payload)) + abs(size - new_size)
        print(name, f'ref={offset:#x}/{size}', f'actual={new_offset:#x}/{new_size}', 'different bytes', differences)
