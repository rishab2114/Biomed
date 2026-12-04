"""Checks for the public checkout: data manifest, verifiers, demo graph and command line."""

import copy
import json
import subprocess
import sys
import unittest
from collections import deque
from hashlib import sha256
from pathlib import Path

import verify
from biomed import upstream
from biomed.context_review import bind_reviews
from biomed.qualified_comparison import verify_receipt_gap
from biomed.qualified_evidence import graph_from_receipt, verify_measurement

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "research" / "hg002_scorer_sensitivity_autosomes.json"


class PublishedReceipts(unittest.TestCase):
    def test_committed_data_match_manifest(self):
        verify.check_manifest()

    def test_published_counts_recompute(self):
        receipt = json.loads((ROOT / "benchmarks" / "results.json").read_text(encoding="utf-8"))
        quiet = lambda *_: None  # noqa: E731
        verify.verify(receipt, report=quiet)
        changed = copy.deepcopy(receipt)
        changed["summary"]["paraphrase"]["arms"]["nested"]["hit_at_10"] += 1
        with self.assertRaisesRegex(ValueError, "Published totals differ"):
            verify.verify(changed, report=quiet)

    def test_missing_upstream_names_the_setup_steps(self):
        with self.assertRaisesRegex(upstream.UpstreamMissing, "ARCHIVE.md"):
            upstream.require(ROOT / "upstream" / "absent" / "graph.py")


class ReceiptVerifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = RECEIPT.read_bytes()
        cls.digest = sha256(cls.raw).hexdigest()
        cls.measurements = {row["id"]: row for row in graph_from_receipt(cls.raw, RECEIPT.name)["measurements"]}
        cls.old = "Measurement:rtg/difficult/old/indel"
        cls.new = "Measurement:rtg/difficult/draft/indel"

    def claim(self, **changes):
        older, newer = self.measurements[self.old], self.measurements[self.new]
        claim = {
            "context": {k: v for k, v in older["context"].items() if k != "truth_release"},
            "releases": [older["context"]["truth_release"], newer["context"]["truth_release"]],
            "delta_pp": 100 * (newer["recall"] - older["recall"]),
        }
        claim.update(changes)
        return claim

    def check(self, claim, digest=None):
        return verify_receipt_gap(claim, RECEIPT, digest or self.digest, self.old, self.new)

    def test_documented_autosomal_indel_gap_is_supported(self):
        result = self.check(self.claim())
        self.assertEqual(result["decision"], "supported")
        self.assertAlmostEqual(result["computed_delta_pp"], -0.692, places=3)

    def test_wrong_number_context_or_receipt_is_not_supported(self):
        self.assertEqual(self.check(self.claim(delta_pp=-1.692))["decision"], "contradicted")
        wrong_sample = self.claim()
        wrong_sample["context"]["sample"] = "HG003"
        self.assertEqual(self.check(wrong_sample)["decision"], "wrong_context")
        self.assertEqual(self.check(self.claim(), digest="0" * 64)["decision"], "insufficient")

    def test_single_measurement_check(self):
        evidence = self.measurements[self.old]
        claim = {"context": dict(evidence["context"]), "recall": evidence["recall"]}
        self.assertEqual(verify_measurement(claim, evidence)["decision"], "supported")
        claim["recall"] += 0.01
        self.assertEqual(verify_measurement(claim, evidence)["decision"], "contradicted")


class ContextReviews(unittest.TestCase):
    graph = {
        "nodes": {"p1": {"pmid": "1", "index": 0, "sha256": "abc"}},
        "edges": [
            {"from": "p1", "relation": "reports_metric", "similarity": 0.8, "status": "model_suggested"},
            {"from": "p1", "relation": "cites", "status": "source_recorded"},
        ],
    }
    review = {"source": "p1", "target_relation": "reports_metric", "assessment": "supported",
              "rationale": "States the metric.", "paper": "1", "passage_index": 0,
              "source_sha256": "abc", "similarity": 0.8}

    def test_unreviewed_suggestions_stay_pending(self):
        edges = bind_reviews(self.graph, [])["edges"]
        self.assertEqual(edges[0]["review"]["decision"], "pending")
        self.assertNotIn("review", edges[1])

    def test_review_binds_only_to_the_exact_passage(self):
        self.assertEqual(bind_reviews(self.graph, [self.review])["edges"][0]["review"]["decision"], "supported")
        with self.assertRaisesRegex(ValueError, "different evidence"):
            bind_reviews(self.graph, [{**self.review, "source_sha256": "changed"}])
        with self.assertRaisesRegex(ValueError, "unknown edge"):
            bind_reviews(self.graph, [{**self.review, "target_relation": "absent"}])


@unittest.skipUnless(upstream.available(), upstream.SETUP_HINT)
class DemoGraph(unittest.TestCase):
    def test_every_measured_score_is_reachable_from_its_sample(self):
        sys.path.insert(0, str(ROOT))
        from mvp.build import load_cases, load_papers
        from biomed.evidence_expander import build_graph

        graph = build_graph(load_cases(), load_papers())
        nodes, edges = graph["nodes"], graph["edges"]
        self.assertEqual((len(nodes), len(edges)), (359, 828))
        neighbours = {}
        for edge in edges:
            neighbours.setdefault(edge["from"], set()).add(edge["to"])
            neighbours.setdefault(edge["to"], set()).add(edge["from"])
        samples = [key for key, node in nodes.items() if node["type"] == "Sample"]
        seen, queue = set(samples), deque(samples)
        while queue:
            for nxt in neighbours.get(queue.popleft(), ()):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        scores = {key for key, node in nodes.items() if node["type"] == "Score"}
        self.assertEqual(len(scores), 36)
        self.assertLessEqual(scores, seen)

    def test_public_demo_builds_from_the_checkout(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "demo.html"
            subprocess.run([sys.executable, "mvp/build.py", "--public", "--output", str(output)], cwd=ROOT,
                           capture_output=True, text=True, check=True)
            html = output.read_text(encoding="utf-8")
        self.assertNotIn("<!-- DATA -->", html)
        start = html.index('id="demo-data"')
        data = json.loads(html[html.index(">", start) + 1:html.index("</script>", start)])
        self.assertEqual([case["id"] for case in data["cases"]], ["HG002", "HG003", "HG005", "HG007"])
        self.assertEqual((len(data["papers"]), data["curatedCount"], data["related"]), (10159, 200, []))


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "biomed", *args], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout

    def test_offline_listing_commands(self):
        self.assertTrue(json.loads(self.run_cli("datasets")))
        self.assertEqual(len(json.loads(self.run_cli("sources"))), 200)

    def test_verify_script_runs(self):
        output = subprocess.run([sys.executable, "verify.py"], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout
        self.assertIn("masked_result   all_passage_search  top 10 107/107", output)



class CompletenessAndConsistency(unittest.TestCase):
    def test_committed_aggregate_matches_receipts(self):
        from research import evaluate_completeness_consistency as module

        committed = json.loads(module.OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(committed, json.loads(json.dumps(module.build(), sort_keys=True)))

    def test_any_versus_complete_and_sign_test(self):
        from research.evaluate_completeness_consistency import paired_complete, sign_test, summarize

        recalls, judged = {"a": 1.0, "b": 0.5, "c": 0.0}, {"a": 2, "b": 2, "c": 1}
        result = summarize(recalls, judged)
        self.assertEqual((result["all_queries"]["any_found"], result["all_queries"]["complete_set"]), (2 / 3, 1 / 3))
        self.assertEqual(result["queries_with_2_or_more_judged"]["queries"], 2)
        self.assertEqual(paired_complete({"a": 1.0, "b": 1.0}, {"a": 0.5, "b": 1.0}, {"a": 2, "b": 2})
                         ["first_only_complete"], 1)
        self.assertAlmostEqual(sign_test(15, 0), 2 / 2 ** 15)
        self.assertEqual(sign_test(0, 0), 1.0)




class ReferenceVersionDecomposition(unittest.TestCase):
    def test_terms_sum_and_committed_output_matches(self):
        import json

        from research import evaluate_reference_version_uncertainty as ref

        built = ref.build()
        committed = json.loads(ref.OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(committed, json.loads(json.dumps(built)))
        hg002 = built["samples"]["HG002"]["classes"]["indel"]["recall_pp"]
        self.assertAlmostEqual(hg002["headline_change"], -3.296, places=3)
        self.assertAlmostEqual(hg002["truth_change_on_shared"], -0.013, places=3)
        for row in built["samples"].values():
            for block in row["classes"].values():
                r = block["recall_pp"]
                self.assertAlmostEqual(r["headline_change"], r["old_scope_restriction"]
                                       + r["truth_change_on_shared"] + r["new_scope_expansion"], places=8)
                self.assertLess(r["truth_change_on_shared"], 0)

    def test_second_caller_matches_preregistered_reading(self):
        from research import evaluate_reference_version_uncertainty as ref

        row = ref.build()["second_caller"]["HG003"]
        for variant, block in row["classes"].items():
            r = block["recall_pp"]
            self.assertAlmostEqual(r["headline_change"], r["old_scope_restriction"]
                                   + r["truth_change_on_shared"] + r["new_scope_expansion"], places=8)
            self.assertGreater(abs(r["scope_total"]), abs(r["truth_change_on_shared"]))
            self.assertLess(abs(row["sanity_check_vs_published_happy"][variant]["difference_pp"]), 0.2)
        self.assertAlmostEqual(row["classes"]["snp"]["recall_pp"]["truth_change_on_shared"], -0.088, places=3)


if __name__ == "__main__":
    unittest.main()
