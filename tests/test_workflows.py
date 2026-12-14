"""The workflows: the organisation's reusable workflows, pinned, and the one required `ci` check.

`ci.yml` runs the tests, builds the site through `reusable-docs.yml` and lints the workflows through
`reusable-actionlint.yml`, each pinned to the reviewed commit of `we-the-rebel-alliance/.github`. Its `ci` job
needs every other job and runs with `if: always()`, so a failed, cancelled or skipped job fails the one check the
organisation's ruleset requires. `docs.yml` publishes through `reusable-docs-publish.yml`, whose deploy job carries
the guard that keeps a pull request, and a manual run on another branch, from publishing.

    python3 -m unittest discover -s tests -v
"""

from pathlib import Path
import re
import unittest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
ROOT = Path(__file__).resolve().parents[1]
PIN = "d4ae29804df00b27eacbb1acc3490d5416725e0d"
# The commit this repository pinned before #25. `reusable-docs-publish.yml` at this commit carries no
# `NODE_EXTRA_CA_CERTS`, and the `boxd` and `boxd-public` runners intercept TLS, so a publish run on `boxd-public`
# failed at `actions/configure-pages` with `self-signed certificate in certificate chain` and nothing published.
# Pinning it, or anything older, brings that failure back (browse-binaries#25).
NO_CA_TRUST = "494b0603415be54b4028b4c33e4f64b1a3d98266"
REUSABLE = "we-the-rebel-alliance/.github/.github/workflows"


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


class CiWorkflow(unittest.TestCase):
    def setUp(self):
        self.ci = text("ci.yml")

    def test_it_runs_on_a_pull_request_a_push_to_master_and_the_merge_queue(self):
        triggers = self.ci.split("\njobs:\n", 1)[0]
        self.assertRegex(triggers, r"(?m)^  pull_request:\s*$")
        self.assertRegex(triggers, r"(?m)^  merge_group:\s*$")
        self.assertRegex(triggers, r"(?m)^    branches: \[master\]$")

    def test_a_superseded_run_is_cancelled_except_on_master(self):
        self.assertIn("group: ci-${{ github.workflow }}-${{ github.ref }}", self.ci)
        self.assertIn("cancel-in-progress: ${{ github.ref != 'refs/heads/master' }}", self.ci)

    def test_the_docs_job_calls_the_reusable_workflow(self):
        block = job(self.ci, "docs")
        self.assertEqual([f"{REUSABLE}/reusable-docs.yml@{PIN}"], own(block, "uses"))
        self.assertIn("      runner: boxd-public", block)

    def test_the_actionlint_job_calls_the_reusable_workflow(self):
        block = job(self.ci, "actionlint")
        self.assertEqual([f"{REUSABLE}/reusable-actionlint.yml@{PIN}"], own(block, "uses"))
        self.assertIn("      runner: boxd-public", block)

    def test_the_repo_check_job_calls_the_organisation_checker(self):
        # Decision 0058: the checker follows `@master`, because `.github` protects that workflow with its own
        # required `ci` check rather than a reviewed commit.
        block = job(self.ci, "repo-check")
        self.assertEqual([f"{REUSABLE}/reusable-repository-check.yml@master"], own(block, "uses"))
        self.assertIn("      runner: boxd-public", block)
        self.assertIn("      kind: tool", block)

    def test_the_tests_job_runs_this_repositorys_tests(self):
        block = "\n".join(job(self.ci, "tests"))
        self.assertIn("python3 -m unittest discover -s tests -v", block)
        self.assertIn("runs-on: boxd-public", block)

    def test_the_required_check_needs_every_other_job(self):
        jobs = set(re.findall(r"(?m)^  ([\w-]+):\s*$", self.ci.split("\njobs:\n", 1)[1])) - {"ci"}
        needs = own(job(self.ci, "ci"), "needs")
        self.assertEqual(1, len(needs))
        listed = {name.strip() for name in needs[0].strip("[]").split(",")}
        self.assertEqual(jobs, listed)

    def test_the_required_check_is_named_ci_and_always_runs(self):
        block = job(self.ci, "ci")
        self.assertEqual(["ci"], own(block, "name"))
        self.assertEqual(["always()"], own(block, "if"))


class DocsWorkflow(unittest.TestCase):
    def setUp(self):
        self.docs = text("docs.yml")

    def test_it_publishes_through_the_reusable_workflow(self):
        block = job(self.docs, "pages")
        self.assertEqual([f"{REUSABLE}/reusable-docs-publish.yml@{PIN}"], own(block, "uses"))
        self.assertIn("      runner: boxd-public", block)

    def test_the_publishing_job_holds_the_pages_permissions(self):
        block = "\n".join(job(self.docs, "pages"))
        self.assertIn("      pages: write", block)
        self.assertIn("      id-token: write", block)

    def test_it_runs_a_push_to_master_and_a_manual_dispatch_only(self):
        triggers = self.docs.split("\njobs:\n", 1)[0]
        self.assertRegex(triggers, r"(?m)^  workflow_dispatch:\s*$")
        self.assertRegex(triggers, r"(?m)^    branches: \[master\]$")
        self.assertNotIn("pull_request", triggers)

    def test_the_pages_steps_and_the_deploy_guard_live_in_the_reusable_workflow(self):
        # configure-pages, upload-pages-artifact and deploy-pages, with the guard that keeps the deploy to a push
        # to master, are in reusable-docs-publish.yml at the pinned commit: the caller holds no Pages step.
        self.assertNotIn("actions/", self.docs)
        self.assertNotIn("github.ref == 'refs/heads/master'", self.docs)


class Pins(unittest.TestCase):
    def test_every_reusable_workflow_is_pinned_to_the_reviewed_commit(self):
        # Choosing which commit to review is the caller's, but one that predates the runner CA trust builds a site
        # and then fails to publish it on `boxd-public`, so `docs.yml` never pins that one.
        for name in ("ci.yml", "docs.yml"):
            for reference in re.findall(r"(?m)^\s+(?:-\s+)?uses:\s*(\S+)", text(name)):
                with self.subTest(workflow=name, uses=reference):
                    if not reference.startswith("we-the-rebel-alliance/.github/"):
                        continue
                    if reference.endswith("/reusable-repository-check.yml@master"):
                        # Decision 0058: the checker follows `@master`, and `.github` protects that workflow with
                        # its own required `ci` check rather than a reviewed commit.
                        continue
                    self.assertEqual(PIN, reference.rpartition("@")[2])

    def test_the_repository_check_follows_master(self):
        reference = own(job(text("ci.yml"), "repo-check"), "uses")[0]
        self.assertEqual("master", reference.rpartition("@")[2])

    def test_every_other_action_is_pinned_by_commit(self):
        for name in ("ci.yml", "docs.yml", "release.yml"):
            for action in re.findall(r"(?m)^\s+(?:-\s+)?uses:\s*(\S+)", text(name)):
                with self.subTest(workflow=name, uses=action):
                    if action.startswith("we-the-rebel-alliance/.github/") or action.startswith("./"):
                        continue
                    self.assertRegex(action, r"@[0-9a-f]{40}$")

    def test_the_publish_pin_carries_the_runners_ca_trust(self):
        # Choosing which commit to review is the caller's, but one that predates the runner CA trust builds a site
        # and then fails to publish it on `boxd-public`, so `docs.yml` never pins that one.
        reference = own(job(text("docs.yml"), "pages"), "uses")[0]
        self.assertNotEqual(NO_CA_TRUST, reference.rpartition("@")[2])

    def test_the_ci_page_names_the_same_commit_as_the_workflows(self):
        page = (ROOT / "docs" / "development" / "ci.md").read_text(encoding="utf-8")
        self.assertIn(PIN, page)
        self.assertNotIn(NO_CA_TRUST, page)


if __name__ == "__main__":
    unittest.main()
