"""Build the derived all-firmware comparison dataset.

The source 32 KiB calibration blocks are not all published in this repository.
Point --bhl-dir and --bsn-dir at local folders containing the original blocks;
each source file is checked by SHA-256 before its decoded tables are added.
The output contains no full firmware images: only RAW map values and metadata.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lab  # noqa: E402

HASH_3BHL_STOCK = "16c91093015d7136e614172b6b8db49edbd6d0cf094ab80ab4e63051a7e92916"
HASH_3BHL_MAIN = "4ba8036e84ef88561f66598cbecb963a607c51cfdceff7b2832ee634b7734414"
HASH_3BSN_STOCK = "fd4bb8c0e25ea299619bd0c0e008717a765b0231b90f29ccad305ee24cbaaf29"
HASH_3BSN_C4 = "f9bceaafa06b91b7e3d8932e24ac006522767c771d77142cf5e7abc3fb063d7d"
HASH_3BSN_A = "c5a0aeaa54b5c5777c337001c14a3e7df06b9215df465384bc246efb057cb30c"
HASH_3BSN_B = "3f3cc3837fe58f787f8a563c760a11fc85185cc397000656738faec029cd8a30"
HASH_3BSN_C0 = "427e30c781889c52cf1bd6f2f91a131f00b42ec25ef902768c434e4a3415188b"

BHL_EXTRA = [
    ("adact8e3", "ADACT 8 E3", "ADACT", "ADACT_20100418__3BHL_MOD8_E3_+.bin",
     "c036260cb4c4567afa94a9810ac063d187917f57c36e37d0a8d33dcf428546c8"),
    ("adact8e2p", "ADACT 8 E2 +", "ADACT", "ADACT_20100418__3BHL_MOD8_E2_+.bin",
     "9e4229ced9baa2a87bd06484e3b3305bfb771ba701219a24a18fd6e91dee315d"),
    ("adact8e2s", "ADACT 8 E2 Складчина", "ADACT", "ADACT_Skladchina__3BHL_MOD8_E2.bin",
     "738e0947d2d82e78f937d7115552aeff3bdbc8ba5cf26d5c96f123e26693e6b4"),
    ("adact9e2", "ADACT 9 E2", "ADACT", "ADACT_D3xD4x__3BHL_MOD9_E2.bin",
     "e36b1d9bd380ba8e727e8d84fc66c058981fb83c4b333c56d39e2f77e17d3689"),
    ("adact9p1", "ADACT 9 пуск 1", "ADACT", "ADACT_D3xD4x__3BHL_MOD9_E2_pusk1.bin",
     "b0996064c55dffd2f1f6a162c4c12427e6c8eb0da85ac69a632960b304bdcb5f"),
    ("adact9p2", "ADACT 9 пуск 2", "ADACT", "ADACT_D3xD4x__3BHL_MOD9_E2_pusk2.bin",
     "1f6a2d28c6962c8f9124878efe91060d0aed849c6d3ccc80053b83c4156ebf87"),
    ("paulusv2", "Paulus V2", "Paulus", "Paulus__Racing_2010_3BHL_V2.bin",
     "6eeb03a8fc36e1c19df2d83c9ef1fed56069f6b80d5143f77794da4bc98348d2"),
    ("pauluse2", "Paulus E2", "Paulus", "Paulus__Racing_2010_3BHL_V2_E2.bin",
     "08e701663025f8ca46d0abc6dda3d7432d7ca76a6271e1544302f138a47c4ab6"),
    ("pauluse2n", "Paulus E2 noEGR", "Paulus", "Paulus__Racing_2010_3BHL_V2_E2_noEGR.bin",
     "071c09aa063454576523ff1549371cd336d915bbca5fd71b2b7da56875ffa36b"),
]

BSN_EXTRA = [
    ("paulusv2", "Paulus V2", "Paulus", "Paulus__Racing_2010_3BSN_V2.bin",
     "4995d536698c5bf02708e6f1803e03eeaf279aa18e51822c4ab76004bfdea50a"),
    ("pauluse2", "Paulus E2", "Paulus", "Paulus__Racing_2010_3BSN_V2_E2.bin",
     "ef15883f04fab6b04942be1052fb1dbf46d1a3efea04ca5c75a1f3f8785b2c84"),
    ("pauluse2n", "Paulus E2 noEGR", "Paulus", "Paulus__Racing_2010_3BSN_V2_E2_noEGR.bin",
     "f763f114441c44f32cd7b78b4e80cfad84252452ba6725ce5729384a76e7a7e6"),
    ("adact8e3", "ADACT 8 E3", "ADACT", "ADACT_20100418__3BSN_MOD8_E3_+.bin",
     "dacdaca094c7b4fddae742b36a100baefade97dea6ec062f9856fd6368236e77"),
    ("adact8e2p", "ADACT 8 E2+", "ADACT", "ADACT_20100418__3BSN_MOD8_E2_+.bin",
     "bbc32e27bb4c7726533c15198b19658d2ae6c28097a62f842b6b3e7169a73b79"),
    ("adact8bad", "ADACT 8 BAD Octan", "ADACT", "ADACT_20100418__3BSN_MOD8_E2_BAD_Octan.bin",
     "936adf4ffaa645aaa65009761ff41f8a8f944718f33c62a58125b71b95a722f9"),
    ("adact8e2s", "ADACT 8 E2 Складчина", "ADACT", "ADACT_Skladchina__3BSN_MOD8_E2.bin",
     "95a08dec17be5dbb1f17823485b611bca41ede4d9f62798e8d1e111217cf1599"),
    ("adact9e3", "ADACT 9 E3", "ADACT", "ADACT_D3xD4x__3BSN_MOD9_E3.bin",
     "249aed7c4c6694c9ee6acdad376b174619cc5c9da479f6611a196815de616e26"),
    ("adact9e2", "ADACT 9 E2", "ADACT", "ADACT_D3xD4x__3BSN_MOD9_E2.bin",
     "3715945ca25a63656c8ed71429ac4b84919ddd20c2b9e1de621c6a91edf420dd"),
    ("adact9e398", "ADACT 9 E3 98", "ADACT", "ADACT_D3xD4x__3BSN_MOD9_E3_Octan98.bin",
     "d489cab7ad5155c280961a5458d339652d4e5929f9331a17d4395a2631903e53"),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if len(data) != 0x8000:
        raise ValueError(f"Expected 32 KiB block: {path}")
    if sha(data) != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return data


def catalog_rows():
    with (ROOT / "comparisons/stock/maps.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    if len(rows) != 398:
        raise ValueError("Expected 398 catalog maps")
    return {
        row["BIN"]: [int(row["Бит"]), int(row["X"]), int(row["Y"]),
                     row["Ось X"].upper() if row["Ось X"] else "",
                     row["Ось Y"].upper() if row["Ось Y"] else ""]
        for row in rows
    }


def build_family(specs, catalog):
    decoded = {item["id"]: lab.decode(item["data"]) for item in specs}
    base = decoded["stock"]
    overrides = {}
    for item in specs:
        if item["id"] == "stock":
            continue
        changed = {}
        for key in catalog:
            data = decoded[item["id"]][key]
            ref = base[key]
            if data["raw"] != ref["raw"] or data["x"] != ref["x"] or data["y"] != ref["y"]:
                changed[key] = [data["x"], data["y"], data["raw"]]
        overrides[item["id"]] = changed
    variants = []
    for item in specs:
        data = item["data"]
        variants.append({
            "id": item["id"], "name": item["name"], "group": item["group"],
            "source": item["source"], "sha256": sha(data),
            "crc": data[0x7FE2:0x7FE4].hex().upper(),
            "crc_ok": lab.check_field(data) == data[0x7FE2:0x7FE4],
            "changed_maps": len(overrides.get(item["id"], {})),
            "distance": [sum(x != y for x, y in zip(data, other["data"])) for other in specs],
        })
    return {
        "variants": variants,
        "base": {key: [base[key]["x"], base[key]["y"], base[key]["raw"]] for key in catalog},
        "overrides": overrides,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bhl-dir", type=Path, required=True)
    parser.add_argument("--bsn-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "comparisons/variants.json")
    args = parser.parse_args()

    catalog = catalog_rows()
    stock_bhl = checked(ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin", HASH_3BHL_STOCK)
    main_bhl = checked(ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin", HASH_3BHL_MAIN)
    bhl_specs = [
        {"id": "stock", "name": "Сток", "group": "Штатная",
         "source": "3BHL_Lacetti_1.4_STOCK_32K.bin", "data": stock_bhl},
        {"id": "main", "name": "3BHL main noEGR E2 (с авто)", "group": "Наша прошивка",
         "source": "3BHL_main_noEGR_E2_32K.bin · 9004N230 / D1090010", "data": main_bhl},
    ]
    for sid, name, group, filename, expected in BHL_EXTRA:
        bhl_specs.append({"id": sid, "name": name, "group": group, "source": filename,
                          "data": checked(args.bhl_dir / filename, expected)})

    stock_bsn = checked(ROOT / "binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin", HASH_3BSN_STOCK)
    bsn_specs = [
        {"id": "stock", "name": "Сток", "group": "Штатная",
         "source": "3BSN_Lacetti_1.6_MT_STOCK_32K.bin", "data": stock_bsn},
    ]
    for sid, name, group, filename, expected in BSN_EXTRA:
        bsn_specs.append({"id": sid, "name": name, "group": group, "source": filename,
                          "data": checked(args.bsn_dir / filename, expected)})

    a_bsn = lab.restore(stock_bsn, "A")
    b_bsn = lab.restore(stock_bsn, "B")
    paulus = checked(args.bsn_dir / "Paulus__Racing_2010_3BSN_V2_E2_noEGR.bin",
                     "f763f114441c44f32cd7b78b4e80cfad84252452ba6725ce5729384a76e7a7e6")
    c0 = bytearray(paulus)
    with (ROOT / "experiments/C/EDDA_C.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            offset = int(row["BIN"], 16) - 0x8000
            c0[offset:offset + 2] = int(row["C0 RAW"]).to_bytes(2, "little")
    c0[0x7FE2:0x7FE4] = lab.check_field(c0)
    c0_bsn = bytes(c0)
    c4_bsn = checked(ROOT / "binaries/3BSN_C4_EDDA_BENCH_ONLY_32K.bin", HASH_3BSN_C4)
    if sha(a_bsn) != HASH_3BSN_A or sha(b_bsn) != HASH_3BSN_B or sha(c0_bsn) != HASH_3BSN_C0:
        raise ValueError("Reconstructed 3BSN experiment does not match expected SHA-256")
    bsn_specs += [
        {"id": "a", "name": "A · E2 noEGR", "group": "Стендовые эксперименты",
         "source": "Восстановлен из стока по experiments/A/BENCH_changes.csv", "data": a_bsn},
        {"id": "b", "name": "B · тест EDDA", "group": "Стендовые эксперименты",
         "source": "A + 40 ячеек EDDA по experiments/B/bytes_A_B.csv", "data": b_bsn},
        {"id": "c0", "name": "C0 · среднее", "group": "Стендовые эксперименты",
         "source": "Paulus E2 noEGR, EDDA = среднее Paulus и ADACT 9 E3 (50/50)", "data": c0_bsn},
        {"id": "c4", "name": "C4 · EDDA +4%", "group": "Стендовые эксперименты",
         "source": "3BSN_C4_EDDA_BENCH_ONLY_32K.bin · C0 + EDDA +4%", "data": c4_bsn},
    ]

    data = {
        "version": 1,
        "catalog": catalog,
        "families": {
            "3bhl": {
                "label": "3BHL · Lacetti 1.4",
                "car": "Lacetti 1.4 · 3BHL · 9004N230",
                "note": "11 блоков: сток, 9 вариантов ADACT/Paulus и 3BHL main noEGR E2 с автомобиля.",
                "defaults": ["stock", "main"],
                "pairs": [
                    {"label": "Сток → main noEGR E2", "a": "stock", "b": "main"},
                    {"label": "Paulus noEGR → main", "a": "pauluse2n", "b": "main"},
                    {"label": "ADACT 9 E2 → main", "a": "adact9e2", "b": "main"},
                ],
                **build_family(bhl_specs, catalog),
            },
            "3bsn": {
                "label": "3BSN · Lacetti 1.6 MT",
                "car": "Lacetti 1.6 MT · 3BSN · 9004J233",
                "note": "15 блоков: сток, 10 вариантов ADACT/Paulus и 4 стендовых эксперимента A/B/C0/C4.",
                "defaults": ["stock", "pauluse2n"],
                "pairs": [
                    {"label": "Сток → Paulus noEGR", "a": "stock", "b": "pauluse2n"},
                    {"label": "C0 → C4 (+4% EDDA)", "a": "c0", "b": "c4"},
                    {"label": "Paulus noEGR → C4", "a": "pauluse2n", "b": "c4"},
                ],
                **build_family(bsn_specs, catalog),
            },
        },
    }
    for family in data["families"].values():
        if not all(variant["crc_ok"] for variant in family["variants"]):
            raise ValueError("Unexpected invalid CRC in a source block")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    args.output.write_text(payload, encoding="utf-8", newline="\n")
    print(args.output, len(payload.encode("utf-8")), sha(payload.encode("utf-8")))


if __name__ == "__main__":
    main()
