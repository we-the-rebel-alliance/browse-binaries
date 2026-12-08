"""The brand guard: no other product's name in this repository's runtime code.

principles#169 (Principle 4.5) asks every standalone product for a guard that reads each tracked runtime file,
drops its comments and fails on a product name its allowlist does not hold. `scripts/brand_guard.py` is that
guard, `scripts/brand-allowlist.json` is its allowlist, and `.github/workflows/ci.yml` runs both proofs in a
`brand` job the `ci` job needs. A guard that cannot fail proves nothing, so the first test is the guard's own
`--self-test`, and the rest hold each rule it states.

    python3 -m unittest discover -s tests -v
"""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST = "scripts/brand-allowlist.json"
# The names the guard bans, assembled here so that this file passes the guard it tests.
NAMES = ("jel" + "ly", "to" + "qan", "ru" + "ne")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


guard = load("brand_guard", ROOT / "scripts" / "brand_guard.py")
CLEAN = '{"removeIn": {}, "allowed": {}}'


def findings(files, allowlist=CLEAN):
    """Every finding for a tree of `path -> text`, whose files are present and read."""
    return guard.scan(sorted(files), dict(files), allowlist)


class SelfTest(unittest.TestCase):
    def test_the_guard_proves_it_fails_on_a_planted_name_a_path_and_a_stale_entry(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "brand_guard.py"), "--self-test"],
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("--self-test failed the planted name", result.stdout)


class Names(unittest.TestCase):
    def test_a_name_in_runtime_code_fails(self):
        found = findings({"scripts/host.py": f'PRODUCT = "{NAMES[0]}"\n'})
        self.assertEqual([f"scripts/host.py: `{NAMES[0]}`, a product name this repository carries in its "
                          "runtime code at line 1"], found)

    def test_a_name_in_any_case_fails(self):
        found = findings({".github/workflows/ci.yml": f"run: echo {NAMES[1].upper()}\n"})
        self.assertEqual(1, len(found))
        self.assertIn(NAMES[1], found[0])

    def test_a_name_in_a_comment_is_not_a_name_the_product_carries(self):
        for path, text in (
            ("scripts/host.py", f"# the {NAMES[0]} mascot\nHOST = 1\n"),
            ("scripts/host.yml", f"# the {NAMES[0]} mascot\nhost: 1\n"),
            ("scripts/host.js", f"// the {NAMES[0]} mascot\nconst host = 1;\n"),
            ("scripts/host.js", f"/* the {NAMES[0]} mascot */\nconst host = 1;\n"),
            ("scripts/host.css", f"/* the {NAMES[0]} mascot */\nhost {{ display: none }}\n"),
        ):
            with self.subTest(path=path, text=text):
                self.assertEqual([], findings({path: text}))

    def test_an_apostrophe_in_a_yaml_word_swallows_no_later_comment(self):
        text = f"name: Check the host's files\n# the {NAMES[0]} mascot\nrun: echo ok\n"
        self.assertEqual([], findings({"scripts/host.yml": text}))
        same = f"owner: the plan's cost\n# the {NAMES[0]} mascot\nrun: echo ok\n"
        self.assertEqual([], findings({"scripts/host.yml": same}))
        # The line the comment sat on is still read, so a name on it fails.
        found = findings({"scripts/host.yml": f"name: Check the host's files\n# {NAMES[0]}\nrun: echo "
                                               f"{NAMES[0]}\n"})
        self.assertEqual([f"scripts/host.yml: `{NAMES[0]}`, a product name this repository carries in its "
                          "runtime code at line 3"], found)

    def test_an_escaped_quote_does_not_close_a_python_triple_string(self):
        # The triple-quoted string runs to its own close, so the `#` of the name after the escaped quote is text.
        found = findings({"scripts/host.py": '"""hello \\""" # the ' + NAMES[1] + '"""\n'})
        self.assertEqual(1, len(found), found)
        self.assertEqual([], findings({"scripts/host.py": f'"""safe"""\n# the {NAMES[1]} mascot\n'}))

    def test_a_block_comment_that_opens_with_a_close_mark_stays_open(self):
        # `/*/` is an opener followed by a slash, not an empty comment: the name after it is inside the comment.
        self.assertEqual([], findings({"scripts/host.js": f"/*/ the {NAMES[0]} mascot */\nconst host = 1;\n"}))
        self.assertEqual([], findings({"scripts/host.css": f"/*/ the {NAMES[0]} mascot */\nhost {{}}\n"}))
        found = findings({"scripts/host.js": f"/*/ the {NAMES[0]} mascot */\nconst host = '{NAMES[0]}';\n"})
        self.assertEqual(1, len(found), found)

    def test_a_name_a_string_carries_is_read(self):
        self.assertEqual([f"scripts/host.py: `{NAMES[0]}.example`, a product name this repository carries "
                          "in its runtime code at line 1"],
                         findings({"scripts/host.py": f'URL = "https://{NAMES[0]}.example"\n'}))

    def test_a_hash_inside_a_token_is_not_a_comment(self):
        found = findings({"scripts/host.yml": f"url: https://example.com/#{NAMES[0]}\n"})
        self.assertEqual(1, len(found), found)

    def test_the_guard_reads_the_path_as_well_as_the_text(self):
        found = findings({f"scripts/{NAMES[1]}_host.py": "HOST = 1\n"})
        self.assertEqual([f"scripts/{NAMES[1]}_host.py: `{NAMES[1]}_host.py`, a product name this repository "
                          "carries in its path"], found)

    def test_an_ordinary_word_that_ends_in_the_compact_clients_letters_passes(self):
        # The compact client's name is banned at a word edge, so `prune` and `runner` still pass. Its plural is
        # the product's name, so it fails as the name does.
        for word in ("prune", "pruned", "pruning", "runner", "runners"):
            with self.subTest(word=word):
                self.assertEqual([], findings({"scripts/host.py": f'WORD = "{word}"\n'}))
        self.assertEqual(1, len(findings({"scripts/host.py": f'NAME = "{NAMES[2]}"\n'})))
        self.assertEqual(1, len(findings({"scripts/host.py": f'NAME = "work_{NAMES[2]}"\n'})))

    def test_outside_runtime_is_not_read(self):
        for path in ("docs/host.py", "tests/host.py", "fixtures/host.py", "site/host.py", "dist/host.js",
                     "CHANGELOG.md", "scripts/host.md"):
            with self.subTest(path=path):
                self.assertEqual([], findings({path: f'NAME = "{NAMES[0]}"\n'}))


class Allowlist(unittest.TestCase):
    def test_a_listed_name_passes_and_an_unlisted_one_fails(self):
        allow = json.dumps({"removeIn": {"example#1": "1.0.0"},
                            "allowed": {"example#1": {"scripts/host.py": [f"{NAMES[0]}host"]}}})
        self.assertEqual([], findings({"scripts/host.py": f'NAME = "{NAMES[0]}host"\n'}, allow))
        self.assertEqual(1, len(findings({"scripts/host.py": f'NAME = "{NAMES[0]}host"\nNAME2 = '
                                                           f'"{NAMES[1]}"\n'}, allow)))

    def test_an_entry_the_tree_no_longer_carries_fails(self):
        allow = json.dumps({"removeIn": {"example#1": "1.0.0"},
                            "allowed": {"example#1": {"scripts/host.py": [f"{NAMES[0]}host"]}}})
        self.assertEqual([f"{ALLOWLIST}: `scripts/host.py` allows `{NAMES[0]}host`, which the file no longer "
                          "writes"], findings({"scripts/host.py": "HOST = 1\n"}, allow))

    def test_an_entry_for_a_missing_file_fails(self):
        allow = json.dumps({"removeIn": {"example#1": "1.0.0"},
                            "allowed": {"example#1": {"scripts/gone.py": [f"{NAMES[0]}host"]}}})
        self.assertEqual([f"{ALLOWLIST}: `scripts/gone.py` is named, but the tree has no such file"],
                         findings({"scripts/host.py": "HOST = 1\n"}, allow))

    def test_a_group_with_no_removal_version_fails(self):
        allow = json.dumps({"allowed": {"example#1": {"scripts/host.py": [f"{NAMES[0]}host"]}}})
        self.assertIn(f"{ALLOWLIST}: `example#1` has no `removeIn`, so its names never leave",
                      findings({"scripts/host.py": f'NAME = "{NAMES[0]}host"\n'}, allow))

    def test_an_allowlist_that_is_not_json_fails(self):
        self.assertEqual([f"{ALLOWLIST}: not JSON"], findings({"scripts/host.py": "HOST = 1\n"}, "{"))

    def test_a_runtime_name_with_no_allowlist_fails(self):
        found = findings({"scripts/host.py": f'NAME = "{NAMES[0]}"\n'}, "")
        self.assertIn(f"{ALLOWLIST}: none, so the brand guard has no allowlist", found)
        self.assertEqual(1, len([f for f in found if f.startswith("scripts/host.py:")]))


class ThisTree(unittest.TestCase):
    def test_the_allowlist_is_the_empty_object_the_task_asks_for(self):
        self.assertEqual({"removeIn": {}, "allowed": {}},
                         json.loads((ROOT / ALLOWLIST).read_text(encoding="utf-8")))

    def test_the_tree_names_no_other_product(self):
        self.assertEqual([], guard.check(ROOT))

    def test_the_guard_runs_from_the_command_line(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "brand_guard.py")],
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("name no other product", result.stdout)


class Workflow(unittest.TestCase):
    """`ci.yml` runs the guard's self-test and the tree check, in a job the `ci` job needs."""

    def setUp(self):
        self.ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    def job(self, name):
        lines = self.ci.splitlines()
        start = next(i for i, line in enumerate(lines) if line == f"  {name}:")
        block = []
        for line in lines[start + 1:]:
            if line.strip() and len(line) - len(line.lstrip()) <= 2 and not line.lstrip().startswith("#"):
                break
            block.append(line)
        return "\n".join(block)

    def test_a_brand_job_runs_both_proofs(self):
        block = self.job("brand")
        self.assertIn("- run: python3 scripts/brand_guard.py --self-test", block)
        self.assertRegex(block, r"(?m)^\s+- run: python3 scripts/brand_guard\.py$")
        self.assertIn("runs-on: boxd-public", block)
        self.assertIn("persist-credentials: false", block)

    def test_the_required_check_needs_the_brand_job(self):
        needs = next(line for line in self.job("ci").splitlines() if "needs:" in line)
        self.assertIn("brand", needs)


if __name__ == "__main__":
    unittest.main()
