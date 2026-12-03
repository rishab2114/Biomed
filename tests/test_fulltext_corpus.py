import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from research.build_fulltext_corpus import inspect_article, main, restore_snapshot


def article(pmc, title, *, doi="", section="Methods", abstract="We measured a publicly available human cohort."):
    return f"""<article><front><article-meta><article-id pub-id-type="pmcid">{pmc}</article-id>
    <article-id pub-id-type="doi">{doi}</article-id><title-group><article-title>{title}</article-title></title-group>
    <abstract><p>{abstract}</p></abstract></article-meta></front><body><sec><title>{section}</title>
    <p>We verified the reference files and used a consistent test set for all sources.</p></sec></body></article>""".encode()


class FullTextCorpusTests(unittest.TestCase):
    def test_requires_fulltext_with_a_matching_pmcid_and_eligible_passage(self):
        source = article("PMC10", "Human genome measurement")
        self.assertEqual(inspect_article(source, "PMC10")["sections"], {"methods": 1})
        self.assertIsNone(inspect_article(source, "PMC11"))
        self.assertIsNone(inspect_article(article("PMC10", "Human genome measurement", section="References"), "PMC10"))

    def test_uses_title_and_abstract_for_scope_screen(self):
        for title, abstract in (("Bacterial isolate comparison", "Human reference material"),
                                ("Variant measurement", "Public statistics from animal samples"),
                                ("Human reference study", "This comparison uses viral genome data")):
            with self.subTest(title=title, abstract=abstract):
                self.assertIsNone(inspect_article(article("PMC10", title, abstract=abstract), "PMC10"))

    def test_build_deduplicates_doi_preserves_prior_and_stops_at_the_exact_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata = root / "metadata" / "genomics"
            metadata.mkdir(parents=True)
            prior_dir = root / "prior"
            prior_dir.mkdir()
            sample = article("PMC10", "Human genome measurement", doi="10.001/first")
            (prior_dir / "PMC10.xml").write_bytes(sample)
            benchmark = root / "prior.json"
            benchmark.write_text(json.dumps({"xml_sha256": {"PMC10": sha256(sample).hexdigest()}}))
            entries = [{"pmcid": f"PMC{i}", "title": f"Human sample {i}"} for i in range(11, 15)]
            (metadata / "000.json").write_text(json.dumps({"resultList": {"result": entries}}))
            inputs = {f"PMC{i}": ET.fromstring(article(f"PMC{i}", f"Human sample {i}",
                                                       doi="10.001/first" if i == 11 else f"10.001/{i}"))
                      for i in range(11, 15)}
            argv = ["build_fulltext_corpus", "--metadata", str(metadata.parent), "--prior-xml", str(prior_dir),
                    "--prior-benchmark", str(benchmark), "--output", str(root / "out"), "--target", "3",
                    "--batch-size", "1"]
            with patch("sys.argv", argv), patch("builtins.print"), patch(
                    "research.build_fulltext_corpus.PubMedCentral.fetch", side_effect=lambda ids: [inputs[i] for i in ids]):
                main()
            manifest = root / "out" / "fulltext_corpus.jsonl"
            rows = [json.loads(line) for line in manifest.read_text().splitlines()]
            self.assertEqual([row["pmcid"] for row in rows], ["PMC10", "PMC12", "PMC13"])
            self.assertEqual(rows[0]["acquisition_group"], "citation_benchmark")
            with patch("research.build_fulltext_corpus.PubMedCentral.fetch") as fetch, patch("builtins.print"):
                restore_snapshot(manifest, prior_dir, root / "out" / "xml", 1)
                fetch.assert_not_called()
