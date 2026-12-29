"""Recursive descent over a C166 linear disassembly of a 512 KiB image.

Inputs (local, not published):
  listing - output of `openc166-sim disasm <image> --base 0x00000 --count 300000`
  image   - the 512 KiB firmware file

Address rules used here (verified on the 3BHL image):
  file offset F = (segment * 0x10000 + offset) & 0x7FFFF for code;
  data address A is mapped through the DPP page register: physical = DPPn << 14 | (A & 0x3FFF),
  file = physical - 0x80000 (calibration block at file 0x8000-0xFFFF).
  Segments 0x10 and above are not mapped and are skipped.
"""
import argparse
import collections
import re
import struct
from pathlib import Path

MASK = 0x7FFFF
DPP_DEFAULT = {0: 0x22, 1: 0x24, 2: 0x23}  # set by the startup code at 0x444
LINE = re.compile(r"^([0-9A-F]{6})\s+([0-9A-F]+)\s+(\S+)\s*(.*)$")


def hexv(token):
    t = token.strip().rstrip(",")
    if t.endswith("H"):
        t = t[:-1]
    return int(t, 16)


def fa(cs, off):
    """File offset of code at segment cs, offset off (None if the segment is not mapped)."""
    if cs >= 0x10:
        return None
    return ((cs << 16) + (off & 0xFFFF)) & MASK


def dpp_file(addr, dpp=DPP_DEFAULT):
    """File offset of data address addr through the DPP registers (None if not in the image)."""
    page = dpp.get(addr >> 14)
    if page is None:
        return None
    f = (page << 14) + (addr & 0x3FFF) - 0x80000
    return f if 0 <= f < 0x80000 else None


def parse_listing(text):
    ins = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            ins[int(m.group(1), 16)] = (len(m.group(2)) // 2, m.group(3), m.group(4).strip())
    return ins


def classify(mn, ops):
    """Return (kind, targets). Kinds: term, call, jump, cond, indirect, plain."""
    if mn in ("RETS", "RET", "RETI", "RETP"):
        return "term", []
    if mn in ("JMPS", "CALLS"):
        seg, off = [hexv(x) for x in ops.split(",")[:2]]
        return ("term" if mn == "JMPS" else "call"), [("abs", seg, off)]
    if "[" in ops and (mn.startswith("JMP") or mn.startswith("CALL")):
        return "indirect", []
    if mn.startswith("J") or mn.startswith("CALL"):
        last = ops.split(",")[-1].strip()
        if not re.match(r"^[0-9A-F]+H$", last):
            return "plain", []
        target = ("rel", hexv(last))
        cc = ops.split(",")[0].strip()
        if mn.startswith("CALL"):
            return "call", [target]
        if cc == "cc_UC":
            return "jump", [target]
        return "cond", [target]
    return "plain", []


class Listing:
    def __init__(self, ins, image, dpp=None):
        self.ins = ins
        self.image = image
        self.dpp = dict(DPP_DEFAULT if dpp is None else dpp)
        self.addrs = sorted(ins)
        self.pos = {a: i for i, a in enumerate(self.addrs)}

    def word(self, addr):
        f = dpp_file(addr, self.dpp)
        if f is None or f + 2 > len(self.image):
            return None
        return struct.unpack_from("<H", self.image, f)[0]

    def table(self, base, count=16):
        out = []
        for i in range(count):
            w = self.word(base + 2 * i)
            if w is None:
                break
            out.append(w)
        return out

    def writer(self, reg, start):
        """Nearest instruction before index start that sets reg (skipping arithmetic on it)."""
        for j in range(start, max(-1, start - 14), -1):
            _, mn, ops = self.ins[self.addrs[j]]
            parts = [p.strip() for p in ops.split(",", 1)]
            if parts[0] != reg:
                continue
            if mn.startswith("MOV"):
                return self.addrs[j], parts[1] if len(parts) > 1 else ""
            if mn in ("ADD", "ADDB", "SUB", "SUBB", "SHL", "SHR"):
                continue
            return self.addrs[j], ops
        return None

    def indirect_targets(self, site):
        """Candidate offsets for CALLI/JMPI [Rn] at site, from a table load before it."""
        _, _, ops = self.ins[site]
        m = re.search(r"\[(R\d+)\]", ops)
        if not m:
            return []
        w = self.writer(m.group(1), self.pos[site] - 1)
        if w is None:
            return []
        origin, src = w
        if src.startswith("#"):
            return [hexv(src[1:])]
        m2 = re.match(r"^\[(R\d+)\+#([0-9A-F]+)H\]$", src)
        if m2:
            return self.table(hexv(m2.group(2) + "H"))
        if re.match(r"^[0-9A-F]+H$", src):
            w0 = self.word(hexv(src))
            return [w0] if w0 is not None else []
        m3 = re.match(r"^\[(R\d+)\]$", src)
        if m3:
            w2 = self.writer(m3.group(1), self.pos[origin] - 1)
            if w2 and w2[1].startswith("#"):
                return self.table(hexv(w2[1][1:]))
            if w2 and re.match(r"^[0-9A-F]+H$", w2[1]):
                return self.table(hexv(w2[1]))
        return []


def descend(lst, seeds):
    """Walk code from seeds [(cs, off, label)]. Returns (visited, bad, unresolved)."""
    visited, bad, unresolved = {}, [], []
    work = collections.deque((cs, off, None, label) for cs, off, label in seeds)
    while work:
        cs, off, prev, why = work.popleft()
        if cs is None or cs >= 0x10:
            bad.append((prev, None, why))
            continue
        f = fa(cs, off)
        if f in visited:
            continue
        if f not in lst.ins:
            bad.append((prev, f, why))
            continue
        prev_file = prev
        while True:
            f = fa(cs, off)
            if f in visited:
                break
            if f not in lst.ins:
                bad.append((prev_file, f, "fallthrough"))
                break
            visited[f] = (prev_file, why)
            length, mn, ops = lst.ins[f]
            kind, targets = classify(mn, ops)
            if kind == "indirect":
                cands = lst.indirect_targets(f)
                if not cands:
                    unresolved.append((f, mn, ops))
                for c in cands:
                    work.append((cs, c, f, f"{mn}[tbl]@{f:05X}"))
            for t in targets:
                nseg, noff = (t[1], t[2]) if t[0] == "abs" else (cs, t[1])
                work.append((nseg, noff, f, f"{mn}@{f:05X}"))
            if kind in ("term", "jump"):
                break
            prev_file = f
            off = (off + length) & 0xFFFF
    return visited, bad, unresolved


def vector_seeds(lst):
    seeds = []
    for v in range(128):
        e = lst.ins.get(v * 4)
        if e and e[1] == "JMPS":
            seg, off = [hexv(x) for x in e[2].split(",")[:2]]
            seeds.append((seg, off, f"vec{v}"))
    return seeds


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("listing", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--seed", action="append", default=[],
                        help="extra entry point as SEG:OFF, hexadecimal, e.g. 9:4230")
    parser.add_argument("--report", type=Path, help="write visited instructions here")
    args = parser.parse_args()
    lst = Listing(parse_listing(args.listing.read_text(encoding="utf-8", errors="replace")),
                  args.image.read_bytes())
    seeds = vector_seeds(lst)
    for item in args.seed:
        seg, off = item.split(":")
        seeds.append((int(seg, 16), int(off, 16), f"seed {item}"))
    visited, bad, unresolved = descend(lst, seeds)
    print(f"instructions listed: {len(lst.ins)}, reachable from vectors/seeds: {len(visited)}")
    print(f"bad transitions: {len(bad)}, unresolved indirect sites: {len(unresolved)}")
    by_bank = collections.Counter(f >> 14 for f in visited)
    print("reachable by 16 KiB bank:", {hex(k << 14): v for k, v in sorted(by_bank.items())})
    if args.report:
        with args.report.open("w", encoding="utf-8") as fh:
            for f in sorted(visited):
                fh.write(f"{f:05X} {lst.ins[f][1]} {lst.ins[f][2]} <- {visited[f][1]}\n")


if __name__ == "__main__":
    main()
