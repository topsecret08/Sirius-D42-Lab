"""Unit and regression tests for the disassembly and donor-matching helpers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import c166_reach as c166  # noqa: E402
from tools import donor_match  # noqa: E402


class AddressMappingTests(unittest.TestCase):
    def test_code_segments_map_to_file_offsets(self):
        self.assertEqual(c166.fa(0x9, 0xE5DC), 0x1E5DC)
        self.assertEqual(c166.fa(0xC, 0x036E), 0x4036E)
        self.assertEqual(c166.fa(0x0, 0x0444), 0x0444)

    def test_unmapped_segment_is_rejected(self):
        self.assertIsNone(c166.fa(0x3F, 0))

    def test_data_addresses_follow_dpp_pages(self):
        self.assertEqual(c166.dpp_file(0x16E0), 0x096E0)
        self.assertEqual(c166.dpp_file(0x1536), 0x09536)
        self.assertEqual(c166.dpp_file(0xADDA), 0x0EDDA)
        self.assertEqual(c166.dpp_file(0x9C4C), 0x0DC4C)
        self.assertIsNone(c166.dpp_file(0xF708))


class ListingTests(unittest.TestCase):
    SAMPLE = "\n".join([
        "000000  FA000802     JMPS    0, 8H",
        "000004  FA091402     JMPS    9, 214H",
        "000008  DB00         RETS",
        "00000A  3D26         JMPR    cc_NZ, 70EH",
        "00000C  AB00         CALLI   cc_UC, [R0]",
    ])

    def test_parse_listing_gives_lengths(self):
        ins = c166.parse_listing(self.SAMPLE)
        self.assertEqual(ins[0x000000][0], 4)
        self.assertEqual(ins[0x00000A][0], 2)
        self.assertEqual(ins[0x000008][1], "RETS")

    def test_classify_kinds(self):
        self.assertEqual(c166.classify("JMPS", "9, 214H"), ("term", [("abs", 9, 0x214)]))
        self.assertEqual(c166.classify("JMPR", "cc_NZ, 70EH"), ("cond", [("rel", 0x70E)]))
        self.assertEqual(c166.classify("RETS", ""), ("term", []))
        self.assertEqual(c166.classify("CALLI", "cc_UC, [R0]"), ("indirect", []))


class DescentTests(unittest.TestCase):
    def test_descent_follows_jumps_and_stops_at_return(self):
        ins = c166.parse_listing("\n".join([
            "000000  FA000802     JMPS    0, 8H",
            "000008  DB00         RETS",
        ]))
        lst = c166.Listing(ins, bytes(0x80000))
        visited, bad, unresolved = c166.descend(lst, [(0, 0, "test")])
        self.assertEqual(sorted(visited), [0x0, 0x8])
        self.assertEqual(bad, [])
        self.assertEqual(unresolved, [])


class DonorMatchTests(unittest.TestCase):
    def test_3bhl_main_reproduces_published_counts(self):
        data = donor_match.load()
        stats = donor_match.summary(donor_match.analyze(data, "3bhl:main", "3bhl:stock"))
        self.assertEqual(stats["changed_data_maps"], 92)
        self.assertEqual(stats["axis_only_maps"], 6)
        self.assertEqual(stats["nontrivial"], 68)
        self.assertEqual(stats["with_exact_donor"], 67)
        self.assertEqual(stats["donor_3bsn_family"], 47)
        self.assertEqual(stats["donor_3bhl_only"], 20)
        self.assertEqual(stats["no_exact_donor"], 1)
        self.assertEqual(stats["axes_match_some_donor"], 25)
        self.assertEqual(stats["axes_differ_from_all_donors"], 42)


if __name__ == "__main__":
    unittest.main()
