"""Find direct C166 table lookups in 3BHL/3BSN full images, without an A2L."""
import argparse
import csv
import re
from pathlib import Path

# Function offset in segment 0x0C -> (element width, axis slot / dimensions).
AXIS = {
    0x5C54: (1, 0), 0x5CF8: (2, 0), 0x5CA4: (1, 1), 0x5D46: (2, 1),
    0x5EAA: (1, 0), 0x5ED0: (1, 1), 0x5EFA: (2, 0),
}
LOOKUP = {
    0x5D98: (1, 1), 0x5DB4: (2, 1), 0x5DCE: (1, 2), 0x5E1C: (2, 2),
    0x5F22: (1, 1), 0x5F2E: (2, 1), 0x5F3A: (1, 2), 0x5F60: (1, 2),
}
CALL = re.compile(rb'\xe6\xfc(..)(.{0,8}?)\xda\x0c(.[\x5c-\x5f])', re.S)


def scan(image):
    if len(image) != 0x80000:
        raise ValueError("Expected 512 KiB image including executable code")
    axes = {}
    for start, width, limit in [(0x8D58, 1, 0x9396), (0x9396, 2, 0xA000)]:
        pos = start
        while pos < limit:
            count = int.from_bytes(image[pos:pos + width], "little")
            if not 2 <= count <= 64:
                break
            axes[pos] = width, count
            pos += width * (1 + count)

    pending = []
    found = {}
    for match in CALL.finditer(image, 0x10000):
        pos = match.start()
        pointer = int.from_bytes(match[1], "little")
        func = int.from_bytes(match[3], "little")
        if pos % 2 or pointer >> 14 not in (0, 2):
            continue
        offset = (pointer & 0x3FFF) + (0xC000 if pointer >= 0x8000 else 0x8000)
        if func in AXIS:
            width, slot = AXIS[func]
            if not slot:
                pending.clear()
            if len(pending) != slot or offset not in axes or axes[offset][0] != width:
                pending.clear()
                continue
            pending.append((offset, match.end()))
        elif func in LOOKUP and not match[2]:
            width, dimensions = LOOKUP[func]
            if len(pending) != dimensions or pos - pending[-1][1] > 12:
                continue
            if dimensions == 2 and pending[1][1] - pending[0][1] > 22:
                continue
            x = pending[-1][0]
            y = pending[0][0] if dimensions == 2 else None
            nx, ny = axes[x][1], axes[y][1] if y else 1
            if offset >= 0x9D00 and offset + nx * ny * width <= 0x10000:
                found.setdefault((offset, width, x, y, nx, ny), []).append(pos)
    return found


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tables = scan(args.image.read_bytes())
    with args.output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["BIN", "bits", "X", "Y", "columns", "rows", "calls"])
        for (a, w, x, y, nx, ny), calls in sorted(tables.items()):
            writer.writerow([hex(a), w * 8, hex(x), hex(y) if y else "", nx, ny,
                             ", ".join(map(hex, calls))])
    print(len(tables), "direct lookup candidates")
