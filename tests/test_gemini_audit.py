import unittest

from audits import gemini_audit as audit


class EditChecks(unittest.TestCase):
    def test_edit_must_match_exactly_once(self):
        ok = {"file": "AGENTS.md", "old_text": "# Working on BioMed", "new_text": "# Working on BioMed!"}
        status, _, diff = audit.check_edit(ok)
        self.assertEqual(status, "applies")
        self.assertIn("+# Working on BioMed!", diff)
        missing = dict(ok, old_text="text that is not in the file")
        self.assertEqual(audit.check_edit(missing)[0], "rejected")

    def test_protected_and_outside_paths_are_rejected(self):
        for name in ("MANIFEST.sha256", "benchmarks/aggregate/pubmed_bridge_2022.json",
                     "research/PREREG_SCIDOCS_COMPLETE_SET.md", "../etc/passwd", "no/such/file.md"):
            with self.subTest(name=name):
                self.assertEqual(audit.check_edit({"file": name, "old_text": "a", "new_text": "b"})[0], "rejected")

    def test_bundle_sends_only_tracked_text_and_lists_large_data(self):
        text, manifest = audit.bundle(30000)
        self.assertIn("AGENTS.md", manifest["sent"])
        self.assertNotIn("research/pubmed_novelty_cache.json", manifest["sent"])
        self.assertIn("research/pubmed_novelty_cache.json", {f["path"] for f in manifest["listed_only"]})
        self.assertFalse(any(name.startswith("upstream/") for name in manifest["sent"]))


if __name__ == "__main__":
    unittest.main()
