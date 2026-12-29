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

    def test_3bhl_tune_hash_crc_and_checksum_bytes(self):
        data = (ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin").read_bytes()
        self.assertEqual(len(data), 0x8000)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "4ba8036e84ef88561f66598cbecb963a607c51cfdceff7b2832ee634b7734414")
        self.assertEqual(lab.check_field(data), data[0x7FE2:0x7FE4])
        self.assertEqual(data[0x7FE0:0x7FE2], b"\xdb\x00")

    def test_3bhl_comparison_counts_and_bytes_csv(self):
        data = lab.bhl_data()
        self.assertEqual(data["meta"]["bytes_diff"], 6580)
        self.assertEqual(data["meta"]["changed_maps"], 92)
        self.assertEqual(data["meta"]["axis_maps"], 24)
        self.assertEqual(data["meta"]["axis_only_maps"], 6)
        self.assertEqual(len(data["affected"]), 98)
        stock = (ROOT / "binaries/3BHL_Lacetti_1.4_STOCK_32K.bin").read_bytes()
        tune = (ROOT / "binaries/3BHL_main_noEGR_E2_32K.bin").read_bytes()
        with (ROOT / "comparisons/3BHL/noEGR_E2_bytes.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, delimiter=";")
            next(reader)
            rows = [row for row in reader if row]
        expected = [(off, a, b) for off, (a, b) in enumerate(zip(stock, tune)) if a != b]
        self.assertEqual(len(rows), 6580)
        self.assertEqual(len(rows), len(expected))
        for row, (off, a, b) in zip(rows, expected):
            self.assertEqual(row, [f"0x{off + 0x8000:04X}", f"0x{off:04X}",
                                    f"{a:02X}", f"{b:02X}"])

    def test_3bhl_maps_csv_matches_comparison_data(self):
        data = lab.bhl_data()
        with (ROOT / "comparisons/3BHL/noEGR_E2_vs_stock_maps.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter=";"))
        self.assertEqual(len(rows), 98)
        self.assertEqual([row["BIN"] for row in rows],
                         sorted(data["affected"], key=lambda k: int(k, 16)))
        self.assertEqual(sum(row["Данные изменены"] == "True" for row in rows), 92)
        self.assertEqual(sum(row["Данные изменены"] == "False" for row in rows), 6)
        for row in rows:
            item = data["maps"][row["BIN"]]
            self.assertEqual(int(row["Δ ячеек"]), item["changed"])
            self.assertEqual(int(row["Всего"]), item["total"])
            self.assertEqual(int(row["Макс |Δ RAW|"]), item["maxabs"])
            self.assertEqual(row["Оси X изменены"], str(item["axchg"]))
            self.assertEqual(row["Оси Y изменены"], str(item["aychg"]))
        edda = next(row for row in rows if row["BIN"] == "0xEDDA")
        self.assertEqual((edda["Δ ячеек"], edda["Всего"], edda["Макс |Δ RAW|"]),
                         ("236", "240", "7209"))

    def test_3bhl_html_matches_generated_output(self):
        html = lab.bhl_compare()
        self.assertTrue(html.startswith(b"<!doctype html>"))
        self.assertNotIn(b"__DATA__", html)
        self.assertEqual(html, (ROOT / "site/3bhl.html").read_bytes())
        index = (ROOT / "site/index.html").read_text(encoding="utf-8")
        self.assertIn("3bhl.html", index)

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
