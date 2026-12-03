"""The files that make the repository readable: AGENTS.md, CONTRIBUTING.md, CHANGELOG.md and CODEOWNERS.

how-we-work/repository-style.md asks every repository for AGENTS.md, a public one for CONTRIBUTING.md, and a
changelog with one section per release. It also asks for `.github/CODEOWNERS`, which names the maintainers' one team
and nothing else. The organisation's SECURITY.md lives once, in `we-the-rebel-alliance/.github`, so a copy here is a
defect: the `defaults` rule of `principles/scripts/repository-check` reports it. Remove one of these files, change its
heading, or add a line to CODEOWNERS, and this test fails.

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

    def test_the_owners_are_the_maintainers_one_line(self):
        codeowners = ROOT / ".github" / "CODEOWNERS"
        self.assertTrue(codeowners.is_file(), ".github/CODEOWNERS is missing")
        self.assertEqual("* @we-the-rebel-alliance/maintainers\n", codeowners.read_text(encoding="utf-8"))


class ActionlintConfig(unittest.TestCase):
    def test_the_config_knows_the_organisations_runners(self):
        config = read(".github/actionlint.yaml")
        for label in RUNNERS:
            with self.subTest(label=label):
                self.assertRegex(config, rf"(?m)^\s+- {re.escape(label)}$")


if __name__ == "__main__":
    unittest.main()
