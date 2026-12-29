"""Regression tests for the published, offline Sirius D42 research data."""
import csv
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lab  # noqa: E402


class RepositoryRegressionTests(unittest.TestCase):
    def setUp(self):
        self.stock = ROOT / "binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin"
        self.c4 = ROOT / "binaries/3BSN_C4_EDDA_BENCH_ONLY_32K.bin"

    def test_published_stock_hash_and_size(self):
        data = self.stock.read_bytes()
        self.assertEqual(len(data), 0x8000)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "fd4bb8c0e25ea299619bd0c0e008717a765b0231b90f29ccad305ee24cbaaf29")

    def test_restore_A_and_B_reproduces_published_hashes(self):
        stock = lab.block(self.stock)
        a, b = lab.restore(stock, "A"), lab.restore(stock, "B")
        self.assertEqual(lab.sha(a), "c5a0aeaa54b5c5777c337001c14a3e7df06b9215df465384bc246efb057cb30c")
        self.assertEqual(lab.sha(b), "3f3cc3837fe58f787f8a563c760a11fc85185cc397000656738faec029cd8a30")
        self.assertEqual(lab.check_field(a), a[0x7FE2:0x7FE4])
        self.assertEqual(lab.check_field(b), b[0x7FE2:0x7FE4])

    def test_decode_checks_all_398_catalog_maps(self):
        decoded = lab.decode(lab.block(self.stock))
        self.assertEqual(len(decoded), 398)
        for item in decoded.values():
            self.assertIn(item["bits"], (8, 16))
            self.assertEqual(len(item["raw"]), (len(item["y"]) or 1))
            self.assertTrue(all(len(row) == len(item["x"]) for row in item["raw"]))

    def test_c4_binary_matches_every_published_byte_change(self):
        data = self.c4.read_bytes()
        self.assertEqual(len(data), 0x8000)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "f9bceaafa06b91b7e3d8932e24ac006522767c771d77142cf5e7abc3fb063d7d")
        with (ROOT / "experiments/C/bytes_C.csv").open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, delimiter=";")
            next(reader)
            count = 0
            for row in reader:
                if not row:
                    continue
                full, offset = int(row[0], 16), int(row[1], 16)
                self.assertEqual(full - 0x8000, offset)
                self.assertEqual(data[offset], int(row[4], 16))
                count += 1
        self.assertEqual(count, 353)
        self.assertEqual(lab.check_field(data), data[0x7FE2:0x7FE4])

    def test_3bhl_main_edda_and_axes_follow_3bsn_stock(self):
        main = lab.decode(lab.block(ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin"))
        stock_bhl = lab.decode(lab.block(ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin"))
        stock_bsn = lab.decode(lab.block(self.stock))
        edda = [v for row in main["0xEDDA"]["raw"] for v in row]
        ref = [v for row in stock_bsn["0xEDDA"]["raw"] for v in row]
        differing = [a - b for a, b in zip(edda, ref) if a != b]
        self.assertEqual(len(edda) - len(differing), 222)
        self.assertEqual(differing, [-1] * 18)
        self.assertEqual(main["0xEDDA"]["y"], stock_bsn["0xEDDA"]["y"])
        self.assertEqual(main["0xEDDA"]["x"], stock_bsn["0xEDDA"]["x"])
        self.assertNotEqual(main["0xEDDA"]["y"], stock_bhl["0xEDDA"]["y"])

    def test_3bhl_tune_hash_crc_and_checksum_bytes(self):
        data = (ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin").read_bytes()
        self.assertEqual(len(data), 0x8000)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "4ba8036e84ef88561f66598cbecb963a607c51cfdceff7b2832ee634b7734414")
        self.assertEqual(lab.check_field(data), data[0x7FE2:0x7FE4])
        self.assertEqual(data[0x7FE0:0x7FE2], b"\xdb\x00")

    def test_compare_dataset_matches_published_blocks(self):
        data = lab.compare_data()
        self.assertEqual(set(data["families"]), {"3bhl", "3bsn"})
        self.assertEqual(len(data["catalog"]), 398)
        bhl, bsn = data["families"]["3bhl"], data["families"]["3bsn"]
        self.assertEqual((len(bhl["variants"]), len(bsn["variants"])), (11, 15))
        self.assertTrue(all(item["crc_ok"] for family in (bhl, bsn)
                            for item in family["variants"]))
        self.assertEqual(len(bhl["variants"]) - 1, len(bhl["overrides"]))
        self.assertEqual(len(bsn["variants"]) - 1, len(bsn["overrides"]))
        cross = data["cross_distance"]
        self.assertEqual((len(cross), len(cross[0])), (11, 15))
        stock_bhl = (ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin").read_bytes()
        stock_bsn = (ROOT / "binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin").read_bytes()
        self.assertEqual(cross[0][0], sum(a != b for a, b in zip(stock_bhl, stock_bsn)))
        self.assertEqual(data["defaults"], ["3bhl:stock", "3bhl:main"])
        hashes = {item["id"]: item["sha256"] for item in bsn["variants"]}
        self.assertEqual(hashes["c0"], "427e30c781889c52cf1bd6f2f91a131f00b42ec25ef902768c434e4a3415188b")
        self.assertEqual(hashes["c4"], "f9bceaafa06b91b7e3d8932e24ac006522767c771d77142cf5e7abc3fb063d7d")

        def merged(family, variant_id, key):
            raw = family["overrides"].get(variant_id, {}).get(key) or family["base"][key]
            return raw[0], raw[1] or [0], raw[2]

        def check_against_binary(family, variant_id, binary):
            decoded = lab.decode(binary)
            for key, item in decoded.items():
                x, y, raw = merged(family, variant_id, key)
                self.assertEqual(x, item["x"], (variant_id, key))
                self.assertEqual(y, item["y"] or [0], (variant_id, key))
                self.assertEqual(raw, item["raw"], (variant_id, key))

        check_against_binary(bhl, "stock", (ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin").read_bytes())
        check_against_binary(bhl, "main", (ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin").read_bytes())
        check_against_binary(bsn, "stock", lab.block(self.stock))
        check_against_binary(bsn, "c4", lab.block(self.c4))
        check_against_binary(bsn, "a", lab.restore(lab.block(self.stock), "A"))
        check_against_binary(bsn, "b", lab.restore(lab.block(self.stock), "B"))

        edda_c0 = merged(bsn, "c0", "0xEDDA")
        edda_c4 = merged(bsn, "c4", "0xEDDA")
        flat_c0 = [v for row in edda_c0[2] for v in row]
        flat_c4 = [v for row in edda_c4[2] for v in row]
        with (ROOT / "experiments/C/EDDA_C.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter=";"))
        for row in rows:
            index = (int(row["BIN"], 16) - 0xEDDA) // 2
            self.assertEqual(flat_c0[index], int(row["C0 RAW"]))
            self.assertEqual(flat_c4[index], int(row["C4 RAW"]))

    @staticmethod
    def pair_stats(data, a, b):
        family_a, id_a = a.split(":", 1)
        family_b, id_b = b.split(":", 1)
        fa, fb = data["families"][family_a], data["families"][family_b]
        ia = next(i for i, v in enumerate(fa["variants"]) if v["id"] == id_a)
        ib = next(i for i, v in enumerate(fb["variants"]) if v["id"] == id_b)
        by_key, affected = {}, []
        data_maps = axis_maps = axis_only = 0
        for key, info in data["catalog"].items():
            def raw_for(family, vid):
                entry = family["overrides"].get(vid, {}).get(key) or family["base"][key]
                return entry[0], entry[1] or [0], entry[2]

            ax, ay, ar = raw_for(fa, id_a)
            bx, by, br = raw_for(fb, id_b)
            diffs = [y - x for row_a, row_b in zip(ar, br)
                     for x, y in zip(row_a, row_b) if x != y]
            ax_changed, ay_changed = ax != bx, ay != by
            data_changed = bool(diffs)
            data_maps += data_changed
            axis_maps += ax_changed or ay_changed
            axis_only += (not data_changed) and (ax_changed or ay_changed)
            if data_changed or ax_changed or ay_changed:
                item = {
                    "k": key, "changed": len(diffs), "total": info[1] * info[2],
                    "mind": min(diffs) if diffs else 0, "maxd": max(diffs) if diffs else 0,
                    "maxabs": max((abs(v) for v in diffs), default=0),
                    "data_changed": data_changed, "axchg": ax_changed, "aychg": ay_changed,
                }
                affected.append(item)
                by_key[key] = item
        if family_a == family_b:
            byte_diff = fa["variants"][ia]["distance"][ib]
        elif family_a == "3bhl":
            byte_diff = data["cross_distance"][ia][ib]
        else:
            byte_diff = data["cross_distance"][ib][ia]
        return {
            "bytes": byte_diff, "data_maps": data_maps,
            "axis_maps": axis_maps, "axis_only": axis_only, "affected": affected, "by_key": by_key,
        }

    def test_compare_pair_statistics(self):
        data = lab.compare_data()
        stock_main = self.pair_stats(data, "3bhl:stock", "3bhl:main")
        self.assertEqual((stock_main["bytes"], stock_main["data_maps"], stock_main["axis_maps"],
                          stock_main["axis_only"], len(stock_main["affected"])),
                         (6580, 92, 24, 6, 98))
        edda = stock_main["by_key"]["0xEDDA"]
        self.assertEqual((edda["changed"], edda["total"], edda["mind"], edda["maxd"]),
                         (236, 240, -3278, 7209))
        bsn_stock = self.pair_stats(data, "3bsn:stock", "3bsn:pauluse2n")
        self.assertEqual((bsn_stock["bytes"], bsn_stock["data_maps"], len(bsn_stock["affected"])),
                         (2069, 18, 18))
        bsn_a = self.pair_stats(data, "3bsn:stock", "3bsn:a")
        self.assertEqual((bsn_a["bytes"], bsn_a["data_maps"], bsn_a["affected"]), (35, 0, []))
        c0_c4 = self.pair_stats(data, "3bsn:c0", "3bsn:c4")
        self.assertEqual((c0_c4["bytes"], c0_c4["data_maps"], len(c0_c4["affected"])), (112, 1, 1))
        self.assertEqual(c0_c4["by_key"]["0xEDDA"]["changed"], 55)
        cross = self.pair_stats(data, "3bhl:stock", "3bsn:stock")
        self.assertEqual(cross["bytes"], 12158)
        self.assertGreater(len(cross["affected"]), 0)
        self.assertEqual(cross, self.pair_stats(data, "3bhl:stock", "3bsn:stock"))

    def test_3bhl_comparison_bytes_and_maps_csv(self):
        data = lab.compare_data()
        stats = self.pair_stats(data, "3bhl:stock", "3bhl:main")
        stock = (ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin").read_bytes()
        tune = (ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin").read_bytes()
        with (ROOT / "comparisons/3BHL/noEGR_E2_bytes.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, delimiter=";")
            next(reader)
            rows = [row for row in reader if row]
        expected = [(off, a, b) for off, (a, b) in enumerate(zip(stock, tune)) if a != b]
        self.assertEqual(len(rows), 6580)
        for row, (off, a, b) in zip(rows, expected):
            self.assertEqual(row, [f"0x{off + 0x8000:04X}", f"0x{off:04X}",
                                    f"{a:02X}", f"{b:02X}"])
        with (ROOT / "comparisons/3BHL/noEGR_E2_vs_stock_maps.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            maps = list(csv.DictReader(stream, delimiter=";"))
        self.assertEqual(len(maps), 98)
        self.assertEqual([row["BIN"] for row in maps],
                         sorted(stats["by_key"], key=lambda k: int(k, 16)))
        self.assertEqual(sum(row["Данные изменены"] == "True" for row in maps), 92)
        self.assertEqual(sum(row["Данные изменены"] == "False" for row in maps), 6)
        for row in maps:
            item = stats["by_key"][row["BIN"]]
            self.assertEqual(int(row["Δ ячеек"]), item["changed"])
            self.assertEqual(int(row["Всего"]), item["total"])
            self.assertEqual(int(row["Макс |Δ RAW|"]), item["maxabs"])
            self.assertEqual(row["Оси X изменены"], str(item["axchg"]))
            self.assertEqual(row["Оси Y изменены"], str(item["aychg"]))
        edda = next(row for row in maps if row["BIN"] == "0xEDDA")
        self.assertEqual((edda["Δ ячеек"], edda["Всего"], edda["Макс |Δ RAW|"]),
                         ("236", "240", "7209"))

    def test_compare_html_matches_generated_output(self):
        html = lab.compare_page()
        self.assertTrue(html.startswith(b"<!doctype html>"))
        self.assertNotIn(b"__DATA__", html)
        self.assertEqual(html, (ROOT / "site/compare.html").read_bytes())
        self.assertNotIn(b"familyTabs", html)
        index = (ROOT / "site/index.html").read_text(encoding="utf-8")
        self.assertIn("compare.html", index)
        redirect = (ROOT / "site/3bhl.html").read_text(encoding="utf-8")
        self.assertIn("compare.html?a=3bhl:stock&b=3bhl:main", redirect)

    def test_edda_csv_has_240_points_and_expected_distribution(self):
        with (ROOT / "experiments/C/EDDA_C.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter=";"))
        self.assertEqual(len(rows), 240)
        deltas = [float(row["C4 vs C0 %"]) for row in rows]
        self.assertEqual(sum(abs(v) < 0.00001 for v in deltas), 185)
        self.assertEqual(sum(abs(v - 4.0) < 0.02 for v in deltas), 40)
        self.assertEqual(sum(0.01 < v < 3.99 for v in deltas), 15)

    def test_full_image_extraction_uses_0x8000_bank(self):
        data = bytes(i % 251 for i in range(0x80000))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "full.bin"
            path.write_bytes(data)
            self.assertEqual(lab.block(path), data[0x8000:0x10000])

    def test_atlas_template_is_fully_expanded(self):
        html = lab.atlas()
        self.assertTrue(html.startswith(b"<!doctype html>"))
        self.assertNotIn(b"__DATA__", html)
        self.assertIn(b"3BSN", html)


if __name__ == "__main__":
    unittest.main()
