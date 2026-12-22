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
