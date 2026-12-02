"""The files that make the repository readable: AGENTS.md, CONTRIBUTING.md, SECURITY.md and CODEOWNERS.

how-we-work/repository-style.md asks every repository for AGENTS.md and `.github/CODEOWNERS`, and a public one for
CONTRIBUTING.md and SECURITY.md beside it. Each opens with its title, AGENTS.md names the checks CI runs, the README
links to the contributing guide, the security policy names a private channel, and the owners are the maintainers'
one line and nothing else. Remove one, change its heading, or add a line to CODEOWNERS, and this test fails.

    python3 -m unittest discover -s tests -v
"""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FILES = ("AGENTS.md", "CONTRIBUTING.md", "SECURITY.md")
CHECKS = (
    "python3 -m unittest discover -s tests -v",
    ".venv/bin/mkdocs build --strict",
)


class RepositoryFiles(unittest.TestCase):
    def test_every_file_is_present_and_opens_with_its_title(self):
        for name in FILES:
            with self.subTest(name=name):
                path = ROOT / name
                self.assertTrue(path.is_file(), f"{name} is missing")
                self.assertRegex(path.read_text(encoding="utf-8"), r"\A# \S")

    def test_the_agents_page_names_the_checks_ci_runs(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for check in CHECKS:
            with self.subTest(check=check):
                self.assertIn(check, agents)

    def test_the_readme_links_to_contributing(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("(CONTRIBUTING.md)", readme)

    def test_the_security_policy_names_a_private_channel(self):
        security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
        self.assertIn("private vulnerability reporting", security)

    def test_the_owners_are_the_maintainers_one_line(self):
        codeowners = ROOT / ".github" / "CODEOWNERS"
        self.assertTrue(codeowners.is_file(), ".github/CODEOWNERS is missing")
        self.assertEqual("* @we-the-rebel-alliance/maintainers\n", codeowners.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
