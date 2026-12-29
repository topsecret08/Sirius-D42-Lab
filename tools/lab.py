"""Offline Sirius D42 analysis. No vehicle connection or flash writer."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
STOCK = "fd4bb8c0e25ea299619bd0c0e008717a765b0231b90f29ccad305ee24cbaaf29"
PAULUS = "f763f114441c44f32cd7b78b4e80cfad84252452ba6725ce5729384a76e7a7e6"
TARGET = {
    "A": "c5a0aeaa54b5c5777c337001c14a3e7df06b9215df465384bc246efb057cb30c",
    "B": "3f3cc3837fe58f787f8a563c760a11fc85185cc397000656738faec029cd8a30",
    "C0": "427e30c781889c52cf1bd6f2f91a131f00b42ec25ef902768c434e4a3415188b",
    "C4": "f9bceaafa06b91b7e3d8932e24ac006522767c771d77142cf5e7abc3fb063d7d",
}
def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=";")
        next(reader)
        yield from reader


def block(path):
    data = path.read_bytes()
    if len(data) == 0x80000:
        return data[0x8000:0x10000]
    if len(data) == 0x8000:
        return data
    raise ValueError("Expected 32 KiB block or 512 KiB full image")


def check_field(data):
    """Empirical model for the 3BSN samples; not a compatibility test."""
    crc = 0
    for byte in data[0xAA:0x7FE2]:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return (crc ^ 0xA1C8).to_bytes(2, "little")


def restore(source, variant):
    expected = STOCK if variant in ("A", "B") else PAULUS
    if sha(source) != expected:
        raise ValueError(f"Wrong input block. Required SHA-256: {expected}")
    result = bytearray(source)
    if variant == "B":
        result = bytearray(restore(source, "A"))
    file, col = {
        "A": ("A/BENCH_changes.csv", 3),
        "B": ("B/bytes_A_B.csv", 3),
        "C0": ("C/bytes_C.csv", 3),
        "C4": ("C/bytes_C.csv", 4),
    }[variant]
    for row in rows(EXPERIMENTS / file):
        if variant == "A":
            row = row[1:]
        offset = int(row[1], 16)
        if not 0 <= offset < len(result) or int(row[0], 16) != offset + 0x8000:
            raise ValueError(f"Bad offset: {row}")
        if result[offset] != int(row[2], 16):
            raise ValueError(f"Unexpected original byte at {offset:#x}")
        result[offset] = int(row[col], 16)
    if sha(result) != TARGET[variant] or check_field(result) != result[0x7FE2:0x7FE4]:
        raise ValueError(f"Invalid reconstruction: {variant}")
    return bytes(result)


def decode(data):
    """Read the shared 398-table layout. All offsets in the catalog are full-image offsets."""
    def read(address, width, count):
        start = int(address, 16) - 0x8000
        end = start + width * count
        if not 0 <= start < end <= len(data):
            raise ValueError(f"Invalid range at {address}")
        return [int.from_bytes(data[i:i + width], "little") for i in range(start, end, width)]

    def axis(address, count):
        if not address:
            return []
        width = 1 if int(address, 16) < 0x9396 else 2
        if read(address, width, 1)[0] != count:
            raise ValueError(f"Unexpected axis length at {address}")
        return read(hex(int(address, 16) + width), width, count)

    result = {}
    for row in rows(ROOT / "comparisons/stock/maps.csv"):
        key, _, bits, nx, ny, ax, ay = row[:7]
        nx, ny = int(nx), int(ny)
        values = read(key, int(bits) // 8, nx * ny)
        result[key] = {
            "bits": int(bits), "x": axis(ax, nx), "y": axis(ay, ny),
            "raw": [values[i:i + nx] for i in range(0, len(values), nx)],
        }
    if len(result) != 398:
        raise ValueError("Incomplete map catalog")
    return result


def compare_data():
    """Load the derived multi-firmware dataset and check its basic structure."""
    path = ROOT / "comparisons/variants.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if len(data.get("catalog", {})) != 398:
        raise ValueError("Incomplete comparison catalog")
    for family in data.get("families", {}).values():
        ids = [item["id"] for item in family["variants"]]
        if len(ids) != len(set(ids)) or not all(
                len(row["distance"]) == len(ids) for row in family["variants"]):
            raise ValueError("Malformed family in comparison dataset")
        if not all(len(row) == 3 for row in family["base"].values()):
            raise ValueError("Malformed baseline maps")
    return data


def compare_page():
    template = (ROOT / "tools/compare.template.html").read_text(encoding="utf-8")
    payload = json.dumps(compare_data(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return template.replace("__DATA__", payload).encode("utf-8")


def atlas():
    source = (EXPERIMENTS / "C/3BSN_Atlas_C.html").read_text(encoding="utf-8")
    raw = source.split("const {db,names,inventory,dist}=", 1)[1].split(";\n", 1)[0]
    data = json.loads(raw)
    template = (ROOT / "tools/atlas.template.html").read_text(encoding="utf-8")
    return template.replace("__DATA__", json.dumps(data)).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("atlas").add_argument("output", type=Path)
    sub.add_parser("compare").add_argument("output", type=Path)
    for command in ("restore", "decode"):
        cmd = sub.add_parser(command)
        if command == "restore":
            cmd.add_argument("variant", choices=TARGET)
        cmd.add_argument("input", type=Path)
        cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "atlas":
            output = atlas()
        elif args.command == "compare":
            output = compare_page()
        elif args.command == "decode":
            output = json.dumps(decode(block(args.input)), indent=2).encode()
        else:
            output = restore(block(args.input), args.variant)
        with args.output.open("xb") as f:
            f.write(output)
        print(args.output, sha(output))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
