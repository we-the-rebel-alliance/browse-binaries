"""The files that make the repository readable: AGENTS.md, CONTRIBUTING.md, CHANGELOG.md and CODEOWNERS.

how-we-work/repository-style.md asks every repository for AGENTS.md, a public one for CONTRIBUTING.md, and a
changelog with one section per release. It also asks for `.github/CODEOWNERS`, which names the organisation's teams
and never a person. The organisation's SECURITY.md lives once, in `we-the-rebel-alliance/.github`, so a copy here is
a defect: the `defaults` rule of `principles/scripts/repository-check` reports it. Remove one of these files, or its
heading, and this test fails.

    python3 -m unittest discover -s tests -v
"""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
FILES = ("AGENTS.md", "CONTRIBUTING.md", "CHANGELOG.md")
CHECKS = (
    "python3 -m unittest discover -s tests -v",
    ".venv/bin/mkdocs build --strict",
)
RUNNERS = ("boxd", "boxd-public", "boxd-windows", "boxd-deploy")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class RepositoryFiles(unittest.TestCase):
    def test_every_file_is_present_and_opens_with_its_title(self):
        for name in FILES:
            with self.subTest(name=name):
                path = ROOT / name
                self.assertTrue(path.is_file(), f"{name} is missing")
                self.assertRegex(path.read_text(encoding="utf-8"), r"\A# \S")

    def test_the_security_policy_is_the_organisations_and_not_a_copy(self):
        self.assertFalse((ROOT / "SECURITY.md").exists(),
                         "SECURITY.md is an organisation default: it lives in we-the-rebel-alliance/.github")

    def test_the_agents_page_names_the_checks_ci_runs(self):
        agents = read("AGENTS.md")
        for check in CHECKS:
            with self.subTest(check=check):
                self.assertIn(check, agents)

    def test_the_readme_links_to_contributing(self):
        self.assertIn("(CONTRIBUTING.md)", read("README.md"))

    def test_the_changelog_has_a_section_for_every_published_release(self):
        releases = re.findall(r"(?m)^## v(\S+)$", read("docs/reference/releases.md"))
        sections = re.findall(r"(?m)^## (\d+\.\d+\.\d+) \(\d{4}-\d{2}-\d{2}\)$", read("CHANGELOG.md"))
        self.assertEqual(releases, sections)


class Codeowners(unittest.TestCase):
    def setUp(self):
        self.rules = {}
        for line in read(".github/CODEOWNERS").splitlines():
            parts = line.split("#", 1)[0].split()
            if parts:
                self.rules[parts[0]] = parts[1:]

    def test_every_file_has_the_plugin_maintainers(self):
        self.assertEqual(["@we-the-rebel-alliance/plugin-maintainers"], self.rules.get("*"))

    def test_the_agents_page_and_the_docs_have_the_contract_maintainers(self):
        for path in ("/AGENTS.md", "/docs/"):
            with self.subTest(path=path):
                self.assertEqual(["@we-the-rebel-alliance/contract-maintainers"], self.rules.get(path))

    def test_no_rule_names_a_person(self):
        for path, owners in self.rules.items():
            for owner in owners:
                with self.subTest(path=path, owner=owner):
                    self.assertEqual("@we-the-rebel-alliance", owner.rsplit("/", 1)[0])


class ActionlintConfig(unittest.TestCase):
    def test_the_config_knows_the_organisations_runners(self):
        config = read(".github/actionlint.yaml")
        for label in RUNNERS:
            with self.subTest(label=label):
                self.assertRegex(config, rf"(?m)^\s+- {re.escape(label)}$")


if __name__ == "__main__":
    unittest.main()
