"""Tests for tools/notices.py. Run: python -m unittest discover -s tools

Uses fake notices text and the committed THIRD_PARTY_NOTICES.md. Nothing is
installed or downloaded.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notices as n  # noqa: E402

F = n.FENCE


def doc(*names, text="Some licence text."):
    return "## Packages\n\n" + "".join(
        f"### {name}\n\nMIT\n\n{F}text\n{text}\n{F}\n\n" for name in names)


class Sections(unittest.TestCase):
    def test_complete_notices_pass(self):
        self.assertEqual(n.problems(doc("fakeone", "faketwo"), {"fakeone", "faketwo"}), [])

    def test_missing_section_fails(self):
        self.assertTrue(n.problems(doc("fakeone"), {"fakeone", "faketwo"}))

    def test_section_without_text_fails(self):
        self.assertTrue(n.problems("### fakeone\n\nMIT\n", {"fakeone"}))

    def test_extra_section_fails(self):
        self.assertTrue(n.problems(doc("fakeone", "stale"), {"fakeone"}))

    def test_names_compare_normalised(self):
        self.assertEqual(n.problems(doc("Fake_One"), {"fake-one"}), [])

    def test_installed_text_must_match(self):
        # pip is always installed and ships a licence file.
        self.assertTrue(n.problems(doc("pip"), {"pip"}))

    def test_open_lines_are_listed_not_failed(self):
        text = doc("fakeone") + "* OPEN: fakeone: something unknown.\n"
        self.assertEqual(n.open_items(text), ["* OPEN: fakeone: something unknown."])
        self.assertEqual(n.problems(text, {"fakeone"}), [])


class RealFiles(unittest.TestCase):
    def test_committed_notices_cover_runtime_dependencies(self):
        self.assertEqual(n.runtime_dependencies(), {"psutil", "plotext"})
        text = n.NOTICES.read_text(encoding="utf-8")
        found = [p for p in n.problems(text, n.runtime_dependencies()) if "differs" not in p]
        self.assertEqual(found, [])

    def test_sbom_reader(self):
        bom = {"bomFormat": "CycloneDX", "specVersion": "1.6",
               "components": [{"type": "library", "name": "Fake_Lib"},
                              {"type": "application", "name": "app"}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.json"
            path.write_text(json.dumps(bom), encoding="utf-8")
            self.assertEqual(n.sbom_packages(path), {"fake-lib"})
            bom["specVersion"] = "1.5"
            path.write_text(json.dumps(bom), encoding="utf-8")
            with self.assertRaises(ValueError):
                n.sbom_packages(path)


if __name__ == "__main__":
    unittest.main()
