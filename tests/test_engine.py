import json
import subprocess
import sys
import unittest

from biomed import upstream
from biomed.engine import ROOT, EvidenceIndex, evaluate, load_papers


@unittest.skipUnless(upstream.available(), upstream.SETUP_HINT)
class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.papers = load_papers(ROOT / "research" / "seed_papers.json")
        cls.index = EvidenceIndex([paper for paper in cls.papers if paper["year"] <= 2022])

    def test_graph_excludes_known_pairs_and_cites_each_hop(self):
        results = self.index.rank("graph mapping", "graph")
        self.assertNotIn("short reads", {result["concept"] for result in results})
        candidate = next(result for result in results if result["concept"] == "genome assembly")
        self.assertGreater(candidate["score"], 0)
        for path in candidate["paths"]:
            self.assertEqual(path[0]["concepts"][0], "graph mapping")
            self.assertEqual(path[-1]["concepts"][-1], "genome assembly")
            self.assertEqual(path[0]["concepts"][1], path[1]["concepts"][0])
            for edge in path:
                self.assertTrue(edge["sources"])
                self.assertTrue(all(source["year"] <= 2022 for source in edge["sources"]))

    def test_methods_score_identical_candidate_pools(self):
        pools = [{row["concept"] for row in self.index.rank("graph mapping", method)}
                 for method in ("graph", "lexical", "popularity")]
        self.assertEqual(pools[0], pools[1])
        self.assertEqual(pools[0], pools[2])

    def test_cutoff_excludes_articles_after_evaluation_window(self):
        replay = evaluate(self.papers, 2022, 2024, 3)
        self.assertEqual(replay["training_papers"], 9)
        self.assertEqual(replay["evaluation_papers"], 4)
        without_newest = [paper for paper in self.papers if paper["year"] <= 2024]
        self.assertEqual(replay, evaluate(without_newest, 2022, 2024, 3))

    def test_empty_and_invalid_inputs_are_actionable(self):
        with self.assertRaisesRegex(ValueError, "No papers"):
            EvidenceIndex([])
        with self.assertRaisesRegex(ValueError, "Unknown concept"):
            self.index.rank("invalid", "graph")
        with self.assertRaisesRegex(ValueError, "must follow"):
            evaluate(self.papers, 2022, 2022, 3)

    def test_cli_rejects_nonpositive_top_and_returns_json(self):
        command = [sys.executable, "-m", "biomed", "explore", "graph mapping", "--as-of", "2022"]
        invalid = subprocess.run(command + ["--top", "0"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("must be at least 1", invalid.stderr)
        valid = subprocess.run(command + ["--top", "1"], cwd=ROOT, capture_output=True, check=True)
        self.assertEqual(len(json.loads(valid.stdout)["candidates"]), 1)

    def test_default_corpus_preserves_seed_and_supports_both_scopes(self):
        expanded = load_papers()
        self.assertEqual(len(expanded), 200)
        self.assertEqual(len({paper["doi"].casefold() for paper in expanded}), 200)
        self.assertEqual(load_papers(edition=100), expanded[:100])
        self.assertEqual(load_papers(edition=120), expanded[:120])
        self.assertEqual(expanded[:len(self.papers)], self.papers)
        for scope, count in (("genomics", 84), ("discovery", 46), ("chemistry", 70)):
            command = [sys.executable, "-m", "biomed", "--scope", scope, "sources"]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, check=True)
            papers = json.loads(result.stdout)
            self.assertEqual(len(papers), count)
            self.assertTrue(all(paper.get("scope", "genomics") == scope for paper in papers))
