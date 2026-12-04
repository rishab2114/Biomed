import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPIED = {
    "rank": "research/evaluate_hybrid_retrieval.py",
    "positions": "research/evaluate_hybrid_retrieval.py",
    "reciprocal": "research/evaluate_hybrid_retrieval.py",
    "shuffled_neighbors": "research/evaluate_graph_attention.py",
    "exact_neighbors": "research/evaluate_litsearch_confirmation.py",
}


def functions(path):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    return {node.name: ast.dump(node) for node in tree.body if isinstance(node, ast.FunctionDef)}


class CopiedHelpers(unittest.TestCase):
    def test_copies_match_the_locked_litsearch_code(self):
        mine = functions("research/evaluate_scidocs_complete_set.py")
        for name, source in COPIED.items():
            with self.subTest(function=name):
                self.assertEqual(mine[name], functions(source)[name])

    def test_graph_score_matches_up_to_the_comment(self):
        mine = functions("research/evaluate_scidocs_complete_set.py")["graph_scores"]
        self.assertEqual(mine, functions("research/evaluate_litsearch_confirmation.py")["graph_scores"])


if __name__ == "__main__":
    unittest.main()


class Pipeline(unittest.TestCase):
    def test_retrieve_and_evaluate_on_a_synthetic_corpus(self):
        try:
            import numpy as np
            from research import evaluate_scidocs_complete_set as run
        except ImportError as missing:
            self.skipTest(f"research extra not installed: {missing}")

        class FakeEncoder:
            def encode(self, texts):
                rng = [np.random.default_rng(sum(map(ord, t))) for t in texts]
                vectors = np.stack([r.normal(size=16) for r in rng])
                return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

        words = ["genome", "variant", "assay", "graph", "protein", "cell", "error", "model"]
        corpus = {f"d{i:03}": f"{words[i % 8]} {words[(i * 3) % 8]} study {i}" for i in range(240)}
        queries = {"q1": "genome variant", "q2": "protein assay"}
        judged = {"q1": {"d000", "d001"}, "q2": {"d010"}}
        rankings = run.retrieve(FakeEncoder(), corpus, queries, ["q1", "q2"], None)
        self.assertEqual(set(rankings), set(run.ARMS))
        summary, paired, rows = run.evaluate(rankings, ["q1", "q2"], judged)
        self.assertEqual(paired["graph_vs_hybrid@100"]["queries"], 2)
        self.assertTrue(all(0 <= block["complete_set"] <= 1 for block in summary.values()))
        self.assertEqual([row["judged"] for row in rows], [2, 1])
