"""The contract: the README's five lines, and the page that says the same in full.

how-we-work/repository-style.md asks every repository for a `## Contract` section right after "What it does", with
five labelled lines, and for docs/reference/contract.md in the Reference nav. Remove a line, or the page, and this
test fails.

    python3 -m unittest discover -s tests -v
"""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("For", "Not for", "Publishes", "Consumes", "Run by")
PAGE = "docs/reference/contract.md"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def heading(text, name):
    """A `## name` heading, with the lines under it to the next `##` heading or the end of the page."""
    return re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", text, flags=re.M | re.S)


class ReadmeContract(unittest.TestCase):
    def setUp(self):
        self.text = read("README.md")
        self.headings = re.findall(r"^##\s+(.+?)\s*$", self.text, flags=re.M)

    def test_the_contract_follows_what_it_does(self):
        if "Contract" not in self.headings:
            self.fail("README.md has no `## Contract` section")
        index = self.headings.index("Contract")
        self.assertEqual("What it does", self.headings[index - 1])
        self.assertEqual("Highlights", self.headings[index + 1])

    def test_the_contract_has_its_five_lines_in_order(self):
        body = heading(self.text, "Contract")
        if body is None:
            self.fail("README.md has no `## Contract` section")
        found = []
        for label in LABELS:
            line = re.search(rf"^\s*[-*]\s+\*\*{re.escape(label)}:\*\*(.*)$", body.group(1), flags=re.M)
            if line is None:
                self.fail(f"the contract has no `**{label}:**` line")
            self.assertTrue(line.group(1).strip(), f"the contract's `**{label}:**` line says nothing")
            found.append(line.start())
        self.assertEqual(sorted(found), found)


class ContractPage(unittest.TestCase):
    def setUp(self):
        path = ROOT / PAGE
        self.assertTrue(path.is_file(), f"{PAGE} is missing")
        self.text = path.read_text(encoding="utf-8")

    def test_the_page_says_the_five_lines_in_full(self):
        found = []
        for label in LABELS:
            line = re.search(rf"^\s*[-*]\s+\*\*{re.escape(label)}:\*\*(.*)$", self.text, flags=re.M)
            if line is None:
                self.fail(f"{PAGE} has no `**{label}:**` line")
            self.assertTrue(line.group(1).strip(), f"{PAGE}'s `**{label}:**` line says nothing")
            found.append(line.start())
        self.assertEqual(sorted(found), found)

    def test_the_reference_nav_reaches_the_page(self):
        nav = read("mkdocs.yml")
        reference = nav.index("  - Reference:")
        development = nav.index("  - Development:")
        self.assertIn("reference/contract.md", nav[reference:development])

    def test_the_readme_links_to_the_page(self):
        self.assertIn("docs/reference/contract.md", read("README.md"))


if __name__ == "__main__":
    unittest.main()
