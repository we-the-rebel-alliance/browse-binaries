"""The docs workflow: its deploy runs only on a push to the default branch, and its build on every trigger.

The rule is how-we-work/repository-style.md, "The deploy runs only on a push to the default branch".
The deploy job carries its own `if:`, so a pull request builds the site and stops, and a manual run on
another branch builds and stops. The push triggers and the guard admit both `main` and `master`, so the
default branch runs them before and after the rename. Remove the guard, or drop either branch, and this
test fails.

    python3 -m unittest discover -s tests -v
"""

from pathlib import Path
import re
import unittest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
GUARD = ("github.event_name == 'push' && "
         "(github.ref == 'refs/heads/main' || github.ref == 'refs/heads/master')")


def text(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def job(workflow, name):
    """One job's lines, from its `  name:` to the next key at that level."""
    lines = workflow.splitlines()
    start = next(i for i, line in enumerate(lines)
                 if re.fullmatch(rf"  {re.escape(name)}:\s*(#.*)?", line))
    block = []
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= 2 and not line.lstrip().startswith("#"):
            break
        block.append(line)
    return block


def own(block, key):
    """A job's own `key:` values, at four spaces: not a step's, and not a step input's."""
    values = [m.group(1) for line in block
              if (m := re.fullmatch(rf"    {key}:\s*(.*?)\s*", line))]
    return [re.sub(r"\s+#.*$", "", value) for value in values]


class DocsWorkflow(unittest.TestCase):
    def setUp(self):
        self.docs = text("docs.yml")

    def test_the_deploy_runs_only_on_a_push_to_the_default_branch(self):
        self.assertEqual([GUARD], own(job(self.docs, "deploy"), "if"))

    def test_the_build_runs_on_every_trigger(self):
        self.assertEqual([], own(job(self.docs, "build"), "if"))

    def test_the_deploy_publishes_what_the_build_built(self):
        self.assertIn("build", own(job(self.docs, "deploy"), "needs"))

    def test_a_manual_run_is_still_a_trigger(self):
        self.assertRegex(self.docs, r"(?m)^  workflow_dispatch:\s*$")


class CiWorkflow(unittest.TestCase):
    def test_the_ci_check_needs_every_other_job(self):
        ci = text("ci.yml")
        jobs = set(re.findall(r"(?m)^  ([\w-]+):\s*$", ci.split("\njobs:\n", 1)[1])) - {"ci"}
        needs = own(job(ci, "ci"), "needs")
        self.assertEqual(1, len(needs))
        listed = {name.strip() for name in needs[0].strip("[]").split(",")}
        self.assertEqual(jobs, listed)


class PushTriggers(unittest.TestCase):
    def test_a_push_to_either_branch_runs_ci_and_the_docs_workflow(self):
        for name in ("ci.yml", "docs.yml"):
            with self.subTest(workflow=name):
                self.assertRegex(text(name), r"(?m)^    branches: \[main, master\]$")


if __name__ == "__main__":
    unittest.main()
