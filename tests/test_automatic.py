from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from importlib.util import find_spec

from biomed import upstream
from biomed.automatic import _read_pubmed, discover


class AutomaticTests(unittest.TestCase):
    def test_missing_abstract_excluded_and_xml_text_preserved(self):
        xml = b"""<PubmedArticleSet>
        <PubmedArticle><MedlineCitation><PMID>1</PMID><Article>
          <ArticleTitle>Matched <i>measurements</i></ArticleTitle>
          <Abstract><AbstractText>Paired values.</AbstractText></Abstract>
        </Article></MedlineCitation></PubmedArticle>
        <PubmedArticle><MedlineCitation><PMID>2</PMID><Article>
          <ArticleTitle>No abstract</ArticleTitle>
        </Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""
        self.assertEqual(_read_pubmed(xml), {"1": "Matched measurements Paired values."})

    @unittest.skipUnless(
        upstream.available() and all(find_spec(name) for name in ("networkx", "pandas", "sklearn")),
        "Needs the pinned upstream projects and optional discovery dependencies",
    )
    def test_source_text_connects_papers_without_concept_tags(self):
        texts = ["Fluorescence absorbance repeatability", "Fluorescence absorbance",
                 "Genome variants repeatability", "Genome variants",
                 "Literature retrieval repeatability", "Literature retrieval"]
        records = []
        for number, document in enumerate(texts):
            records.append(f"<PubmedArticle><MedlineCitation><PMID>{number}</PMID><Article>"
                           f"<ArticleTitle>{document}</ArticleTitle><Abstract><AbstractText>{document}"
                           "</AbstractText></Abstract></Article></MedlineCitation></PubmedArticle>")
        papers = [{"id": str(index), "title": document, "url": f"https://pubmed.ncbi.nlm.nih.gov/{index}/",
                   "year": 2024, "scope": ("chemistry", "genomics", "discovery")[index // 2]}
                  for index, document in enumerate(texts)]
        with TemporaryDirectory() as folder:
            source = Path(folder) / "papers.xml"
            source.write_text("<PubmedArticleSet>" + "".join(records) + "</PubmedArticleSet>", encoding="utf-8")
            result = discover(papers, [source], top=2)
            all_pairs = discover(papers, [source], top=2, all_field_pairs=True)
        for method in ("cross_engine_paths", "graph_shared_neighbours"):
            self.assertTrue(result["top_pairs"][method])
            evidence = result["top_pairs"][method][0]["paths"][0]
            self.assertEqual({source["scope"] for edge in evidence for source in edge["papers"]},
                             {"chemistry", "genomics"})
        self.assertEqual(set(all_pairs["field_pairs"]), {"chemistry-genomics", "chemistry-discovery", "discovery-genomics"})
        self.assertEqual(all_pairs["field_pairs"]["chemistry-genomics"]["top_pairs"], result["top_pairs"])
        for name, lane in all_pairs["field_pairs"].items():
            self.assertTrue(lane["top_pairs"]["cross_engine_paths"])
            self.assertTrue(set(f"{field}_term" for field in name.split("-"))
                            <= set(lane["top_pairs"]["cross_engine_paths"][0]))
