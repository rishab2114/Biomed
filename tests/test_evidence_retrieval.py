from collections import Counter
from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    import numpy as np

    from research import run_evidence_retrieval as retrieval
except ModuleNotFoundError as error:
    raise unittest.SkipTest(f"Optional evaluation dependency unavailable: {error.name}") from error


ANCHOR = {"paper": "PMC1", "locator": "body/p[1] sentence 1",
          "xml_sha256": "xml-original", "passage_sha256": "sentence-original"}


def receipt_for(passage, *, papers=("PMC1",), repetitions=1):
    rows = []
    for query_id, kind in (("E001", "paraphrase"), ("E002", "masked_result")):
        arms = {arm: {"papers": list(papers) if arm != "all_passage_search" else None,
                      "passages": [passage] * repetitions} for arm in retrieval.ARMS}
        rows.append({"id": query_id, "type": kind, "graph_slots": 0, "rewired_slots": 0, "arms": arms})
    return {"paper_budget": retrieval.PAPER_BUDGET, "returned_passage_budget": retrieval.PASSAGE_BUDGET,
            "rows": rows}


class EvidenceRetrievalTests(unittest.TestCase):
    def test_shortlist_protects_base_papers_and_backfills_unused_route_slots(self):
        scores = np.arange(20, 0, -1, dtype=float)
        plain = np.arange(len(scores))
        routes = {0: {1: .99, 16: .85}, 1: {16: .97, 15: .90}, 5: {19: .99}}
        result, count = retrieval.shortlist(scores, plain, routes)
        self.assertEqual(result, [*range(8), 15, 16, 8, 9])
        self.assertEqual(count, 2)
        self.assertEqual(len(set(result)), retrieval.PAPER_BUDGET)
        self.assertEqual(retrieval.shortlist(scores, plain, {}), (list(range(12)), 0))

    def test_rewiring_preserves_directed_degrees_and_source_weights(self):
        routes = {a: {a + 5: .8, (a + 1) % 5 + 5: .7} for a in range(5)}
        actual, stats = retrieval.rewired(routes, seed=20261204)
        self.assertEqual((actual, stats), retrieval.rewired(routes, seed=20261204))
        self.assertEqual({a: sorted(dest.values()) for a, dest in routes.items()},
                         {a: sorted(dest.values()) for a, dest in actual.items()})
        self.assertEqual(Counter(b for dest in routes.values() for b in dest),
                         Counter(b for dest in actual.values() for b in dest))
        self.assertTrue(all(a not in dest for a, dest in actual.items()))
        self.assertGreater(stats["swaps"], 0)
        self.assertLess(stats["edges_preserved"], sum(map(len, routes.values())))

    def test_rank_filters_by_shortlist_at_equal_output_depth(self):
        names = [f"PMC{i:02}" for i in range(14)]
        passages = [SimpleNamespace(paper_id=paper, locator=f"sentence {j}", text=f"{paper} {j}", xml_sha256="fixture")
                    for paper in names for j in range(2)]
        source_scores = np.arange(14, 0, -1)
        passage_scores = np.arange(len(passages))
        query = {"id": "E001", "type": "paraphrase", "query": "What was measured?"}
        with TemporaryDirectory() as tmp_dir, redirect_stdout(io.StringIO()):
            path = Path(tmp_dir) / "ranked.json"
            with (patch.object(retrieval, "Encoder"),
                  patch.object(retrieval, "restricted_routes", return_value={0: {13: .9}, 1: {12: .8}}),
                  patch.object(retrieval, "index_scores", side_effect=[[source_scores], [passage_scores]])):
                retrieval.rank([query], dict.fromkeys(names, "paper metadata"), passages, Path("fixture"), path)
            arms = retrieval.load(path)["rows"][0]["arms"]
        self.assertEqual(arms["all_passage_search"]["passages"][0]["paper"], names[-1])
        self.assertEqual(arms["nested"]["passages"][0]["paper"], names[-1])
        self.assertNotIn(names[-1], arms["hybrid"]["papers"])
        for arm, pick in arms.items():
            self.assertEqual(len(pick["passages"]), retrieval.PASSAGE_BUDGET)
            if arm != "all_passage_search":
                self.assertEqual(len(set(pick["papers"])), retrieval.PAPER_BUDGET)
                self.assertTrue({p["paper"] for p in pick["passages"]} <= set(pick["papers"]))

    def test_exact_anchor_requires_both_source_and_sentence_hashes(self):
        keys = dict.fromkeys(("E001", "E002"), ANCHOR)
        with TemporaryDirectory() as tmp_dir, redirect_stdout(io.StringIO()):
            path = Path(tmp_dir) / "results.json"
            for changed in ("xml_sha256", "passage_sha256", "locator"):
                with self.subTest(changed=changed):
                    retrieval.score(keys, receipt_for({**ANCHOR, changed: "changed"}), path)
                    self.assertIsNone(retrieval.load(path)["rows"][0]["arms"]["nested"]["rank"])
            retrieval.score(keys, receipt_for(ANCHOR), path)
            self.assertEqual(retrieval.load(path)["rows"][0]["arms"]["nested"]["rank"], 1)

    def test_scorer_rejects_overbudget_or_out_of_shortlist_passages(self):
        keys = dict.fromkeys(("E001", "E002"), ANCHOR)
        too_many = receipt_for(ANCHOR, repetitions=retrieval.PASSAGE_BUDGET + 1)
        wrong_paper = receipt_for(ANCHOR, papers=("PMC2",))
        with TemporaryDirectory() as tmp_dir, redirect_stdout(io.StringIO()):
            path = Path(tmp_dir) / "results.json"
            for result, message in ((too_many, "passage budget"), (wrong_paper, "outside its paper shortlist")):
                with self.subTest(message=message):
                    with self.assertRaisesRegex(ValueError, message):
                        retrieval.score(keys, result, path)
                    self.assertFalse(path.exists())
