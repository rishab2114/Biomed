import unittest

from research import run_many_callers as m


class ManyCallersTests(unittest.TestCase):
    def test_selection_matches_the_plan(self):
        self.assertEqual({t: len(ids) for t, ids in m.TECHNOLOGY.items()},
                         {"illumina": 12, "pacbio": 7, "nanopore": 2, "combined": 7})
        self.assertEqual(len(m.CLASS_OF), 28)
        self.assertTrue(set(m.SUBSET) <= set(m.CLASS_OF))

    def test_exact_rank_sum(self):
        self.assertAlmostEqual(m.exact_rank_sum([1, 2, 3], [4, 5, 6]), 1 / 20)
        self.assertAlmostEqual(m.exact_rank_sum([4, 5, 6], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(m.exact_rank_sum([1, 1], [1, 1]), 1.0)




class UnionChecks(unittest.TestCase):
    def test_masks_preserve_shared_and_check_union(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for label, span in (("old", "1\t5"), ("new", "4\t8")):
                folder = root / "truth" / "HG" / label
                folder.mkdir(parents=True)
                (folder / "confident.bed").write_text("chr1\t" + span + "\n")
            beds, mask = m.masks(root, "HG", "old", "new")
            self.assertEqual(mask[b"chr1"][0], [(1, 8)])
            self.assertEqual(beds["old", "shared"].read_text(), "chr1\t4\t5\n")
            self.assertEqual(beds["new", "all"].read_text(), "chr1\t4\t8\n")

    def test_query_counts_old_only_new_only_and_overlapping_deletion_once(self):
        import gzip
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            vcf = Path(d) / "x.vcf.gz"
            mask = m.union_mask({"chr1": [(1, 5)]}, {"chr1": [(4, 8)]})
            ref = (b"A" * 10, {b"chr1": (0, 10)}, "fixture")
            with gzip.open(vcf, "wt") as f:
                f.write("##contig=<ID=chr1,length=10>\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tHG\n")
                for pos, allele in [(1, "AC"), (2, "C"), (5, "A"), (8, "G"), (9, "G")]:
                    f.write(f"chr1\t{pos}\t.\t{allele}\tT\t.\tPASS\t.\tGT\t0/1\n")
            result = m.check_query(vcf, mask, ref)
            self.assertEqual((result["records_assessed"], result["ref_mismatches_assessed"]), (4, 3))
            with self.assertRaisesRegex(ValueError, "no assessed"):
                m.check_query(vcf, {}, ref)
            with self.assertRaisesRegex(ValueError, "contig length"):
                m.check_query(vcf, mask, (b"A" * 9, {b"chr1": (0, 9)}, "fixture"))

    def test_empty_release_rejected(self):
        with self.assertRaises(ValueError):
            m.union_mask({}, {"chr1": [(1, 5)]})


    def test_legacy_score_not_reused(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(ValueError, "legacy score"):
            m.score_one(None, None, None, "HG", "old", "all", None, Path(d), "new-config")

    def test_figure_matches_results(self):
        from research.plot_scope_share import FIGURE, primary, render

        snvs, indels = primary().values()
        self.assertEqual(sum(snvs[k] > .5 and indels[k] > .5 for k in snvs), 39)
        self.assertEqual(render(), FIGURE.read_text())

    def test_revision_text_matches_results(self):
        from research.audit_manuscript import MANUSCRIPT, expected

        text = MANUSCRIPT.read_text()
        self.assertEqual([line for line in expected() if line not in text], [])


if __name__ == "__main__":
    unittest.main()
