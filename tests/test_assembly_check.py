import unittest

from research.run_assembly_check import classify, father, in_intervals, locate, merged, paf_blocks


def find(blocks, pos):
    blocks = sorted(blocks)
    return locate(blocks, [b[0] for b in blocks], max(b[1] - b[0] for b in blocks), pos)


class Assembly(unittest.TestCase):
    def test_paf_both_strands(self):
        def line(strand):
            return "\t".join(["q", "1000", "100", "200", strand, "chr1", "9999", "500", "598", "90", "60000", "60",
                              "tp:A:P", "cg:Z:40M4I30M2D26M"])
        plus = paf_blocks([line("+")])["chr1", "q"]
        self.assertEqual([b[:3] for b in plus], [(500, 540, 100), (540, 570, 144), (572, 598, 174)])
        self.assertEqual(find(plus, 541), (145, "+"))
        minus = paf_blocks([line("-")])["chr1", "q"]
        self.assertEqual(find(minus, 500), (199, "-"))
        self.assertEqual(find(minus, 597), (100, "-"))
        self.assertEqual(find(plus, 571), "-")

    def test_short_secondary_and_low_quality_are_dropped(self):
        base = ["q", "1000", "0", "10", "+", "chr1", "9999", "0", "10", "10", "60000", "60", "tp:A:P", "cg:Z:10M"]
        for i, value in ((10, "49999"), (11, "4"), (12, "tp:A:S")):
            changed = list(base)
            changed[i] = value
            self.assertFalse(paf_blocks(["\t".join(changed)]))

    def test_locate_needs_exactly_one_block(self):
        blocks = [(0, 100, 0, "+", 1), (50, 150, 900, "+", 2), (300, 400, 5, "+", 2)]
        self.assertIsNone(find(blocks, 60))
        self.assertEqual(find(blocks, 120), (970, "+"))
        self.assertIsNone(find(blocks, 200))  # the gap is longer than 50 bp

    def test_intervals(self):
        spans = merged([(5, 10), (8, 20), (30, 31)])
        self.assertEqual(spans, [(5, 20), (30, 31)])
        self.assertEqual([in_intervals(spans, p) for p in (4, 5, 19, 20, 30, 31)],
                         [False, True, True, False, True, False])

    def test_classify(self):
        def row(letters, gt="0/1"):
            return ["chr1", 1, "G", "A", gt, "difficult", letters, 0, 0]
        self.assertEqual(classify(row("AAGG"), 0)[0], "concordant")
        self.assertEqual(classify(row("GAGG"), 0)[0], "discordant")
        self.assertEqual(classify(row("GAGG"), 1)[0], "concordant")
        self.assertEqual(classify(row("-AGG"), 0)[0], "discordant")
        self.assertEqual(classify(row("AA!."), 0)[0], "no_call")

    def test_father_uses_paternal_copy_of_het_sites_only(self):
        rows = [["chr1", 1, "G", "A", "0/1", "difficult", "GGAA", 0, 0],
                ["chr1", 2, "G", "A", "0/1", "difficult", "AAGG", 0, 0],
                ["chr1", 3, "G", "A", "1/1", "difficult", "AAAA", 0, 0],
                ["chr1", 4, "G", "A", "0/1", "difficult", "AA..", 0, 0]]
        out = father(rows, 0)
        self.assertEqual((out["het_sites"], out["paternal_copy_has_alt"]), (2, 1))


if __name__ == "__main__":
    unittest.main()
