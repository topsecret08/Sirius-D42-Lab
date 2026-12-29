"""Find calibration maps of one published block that match other blocks exactly.

Input: comparisons/variants.json (built by tools/build_variants.py). A map is a
donor match when another block has identical RAW values at the same address.
Trivial maps (fewer than 8 cells or fewer than 3 distinct values) are reported
but not counted as matches.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ROOT / "comparisons/variants.json"


def load(path=VARIANTS):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def gid_list(data):
    return [f"{fam}:{v['id']}" for fam, fdata in data["families"].items() for v in fdata["variants"]]


def map_entry(data, gid, key):
    fam, vid = gid.split(":", 1)
    fdata = data["families"][fam]
    raw_entry = fdata["overrides"].get(vid, {}).get(key) or fdata["base"][key]
    x, y, raw = raw_entry
    return tuple(x), tuple(y) if y else (0,), raw


def flat(raw):
    return tuple(v for row in raw for v in row)


def donor_group(gid):
    fam, vid = gid.split(":", 1)
    if fam == "3bsn":
        return "3BSN"
    if vid == "stock":
        return "stock3BHL"
    return "3BHL"


def analyze(data, target, reference):
    gids = [g for g in gid_list(data) if g != target]
    rows = []
    for key, meta in data["catalog"].items():
        tx, ty, traw = map_entry(data, target, key)
        rx, ry, rraw = map_entry(data, reference, key)
        tflat = flat(traw)
        data_changed = tflat != flat(rraw)
        axes_changed = (tx, ty) != (rx, ry)
        if not data_changed and not axes_changed:
            continue
        nontrivial = len(tflat) >= 8 and len(set(tflat)) >= 3
        donors, axis_match = [], False
        if data_changed and nontrivial:
            for g in gids:
                dx, dy, draw = map_entry(data, g, key)
                if flat(draw) == tflat:
                    donors.append(g)
                    if (dx, dy) == (tx, ty):
                        axis_match = True
        groups = sorted({donor_group(g) for g in donors})
        rows.append({
            "map": key, "nx": meta[1], "ny": meta[2], "bits": meta[0],
            "data_changed": data_changed, "axes_changed": axes_changed,
            "nontrivial": nontrivial, "donors": donors, "donor_groups": groups,
            "axes_match_donor": axis_match if donors else None,
        })
    return rows


def summary(rows):
    changed = [r for r in rows if r["data_changed"]]
    nontriv = [r for r in changed if r["nontrivial"]]
    with_donor = [r for r in nontriv if r["donors"]]
    has_3bsn = [r for r in with_donor if "3BSN" in r["donor_groups"]]
    only_3bhl = [r for r in with_donor if "3BSN" not in r["donor_groups"]]
    axes_ok = [r for r in with_donor if r["axes_match_donor"]]
    return {
        "changed_data_maps": len(changed),
        "axis_only_maps": sum(1 for r in rows if not r["data_changed"]),
        "nontrivial": len(nontriv),
        "with_exact_donor": len(with_donor),
        "donor_3bsn_family": len(has_3bsn),
        "donor_3bhl_only": len(only_3bhl),
        "no_exact_donor": len(nontriv) - len(with_donor),
        "axes_match_some_donor": len(axes_ok),
        "axes_differ_from_all_donors": len(with_donor) - len(axes_ok),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", default="3bhl:main", help="block to examine, family:id")
    parser.add_argument("--reference", default="3bhl:stock", help="block to compare with")
    parser.add_argument("--csv", type=Path, help="write per-map table here")
    args = parser.parse_args()
    data = load()
    rows = analyze(data, args.target, args.reference)
    stats = summary(rows)
    for name, value in stats.items():
        print(f"{name}: {value}")
    if args.csv:
        with args.csv.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh, delimiter=";", lineterminator="\n")
            writer.writerow(["map", "nx", "ny", "bits", "data_changed", "axes_changed", "nontrivial",
                             "donors", "donor_groups", "axes_match_donor"])
            for r in sorted(rows, key=lambda r: int(r["map"], 16)):
                writer.writerow([r["map"], r["nx"], r["ny"], r["bits"], r["data_changed"],
                                 r["axes_changed"], r["nontrivial"], " | ".join(r["donors"]),
                                 " | ".join(r["donor_groups"]), r["axes_match_donor"]])


if __name__ == "__main__":
    main()
