#!/usr/bin/env python3
"""The brand guard: no other product's name in this repository's runtime code.

    python3 scripts/brand_guard.py
    python3 scripts/brand_guard.py --self-test

Every tracked runtime file is read with its comments dropped, and each product name it carries, in any case,
must be named in `scripts/brand-allowlist.json` for that file. A name the allowlist does not hold fails, and
an allowlist entry the tree no longer carries fails, so the list can only fall. The path is read too: a file
called after a product names it as plainly as a line of code.

The names are assembled from fragments, so this file carries none of them and passes the check it runs.

principles#169 carries the rule (Principle 4.5): a standalone product names its own product, or a neutral word
for a client, app and host, and never another product's brand.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST = "scripts/brand-allowlist.json"

# The product words, split so that neither half is the name. A name begins where the product's name begins and
# carries the characters a name, path or type uses, so `host-name`, `Host.Name` and `hostName` are all names.
NAMES = ("jel" + "ly", "to" + "qan")
# The compact client's four-letter repository name, banned at a word edge so `prune` and `runner` still pass. An
# edge is a byte that is not a letter or a digit, so an underscore still starts it and `work_<name>` fails.
COMPACT = "ru" + "ne"
TOKEN = re.compile(r"(?:(?:%s)[-\w.+]*|(?<![A-Za-z0-9])%ss?(?![A-Za-z0-9]))" % ("|".join(NAMES), COMPACT), re.I)
# A runtime file is code or configuration that runs: the scripts, the workflows and the site's own files.
RUNTIME = re.compile(r"\.(?:py|mjs|cjs|js|jsx|ts|tsx|sh|bash|ya?ml|json|toml|tf|html|css)$")
# Docs, tests and build output may discuss or exercise a name; a changelog records the names it shipped under.
OUTSIDE = {"docs", "test", "tests", "fixtures", "evals", "node_modules", "vendor", "site", "dist", "build",
           "coverage"}
HISTORY = re.compile(r"(?:^|/)(?:CHANGELOG[^/]*|package-lock\.json|bun\.lockb?|pnpm-lock\.ya?ml"
                     r"|npm-shrinkwrap\.json|yarn\.lock)$")
# A comment's opener, by the language the suffix names, and the quotes a string opens with. A string is kept:
# a name in a URL or a sentence is still read, because the product sends it.
COMMENTS = {
    "python": ("#", None, "\"'", True),
    "hash": ("#", None, "\"'", False),
    "script": ("//", "/*", "\"'`", False),
    "style": (None, "/*", "\"'", False),
    "html": (None, "<!--", "\"'", False),
}


def lexer(path):
    """How a file's comments are written, from its name."""
    if path.endswith((".py", ".pyi")):
        return "python"
    if path.endswith((".yml", ".yaml", ".sh", ".bash", ".toml", ".tf", ".conf", ".ini", ".env")):
        return "hash"
    if path.endswith((".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")):
        return "script"
    if path.endswith(".css"):
        return "style"
    if path.endswith((".html", ".htm")):
        return "html"
    return "plain"


def strip_comments(text, line_comment, block_comment, quotes, triples, hash_only=False):
    """A file's text with its comments dropped and its strings, templates and quotes kept.

    A Python triple-quoted string is one string, quotes and all, and a backslash escapes inside it as it does in a
    single-quoted one, so an escaped quote never closes the string early. A block comment runs to its own close,
    searched from past its opener, so `/*/` stays open. A `#` begins a comment at the start of a line, after
    whitespace, or after `:` and `-`, so a `#` inside a token such as `https://example.com/#host` stays and the name
    after it is read. An apostrophe inside an unquoted word opens no string, so a YAML scalar such as
    `Check the host's files` swallows no later comment.
    """
    out, index, size, closing = [], 0, len(text), None
    while index < size:
        if closing:
            if text.startswith(closing, index):
                out.append(closing)
                index += len(closing)
                closing = None
                continue
            if text[index] == "\\" and not (hash_only and closing == "'"):
                # A single-quoted YAML, TOML or shell string has no escape, so its backslash is a character; every
                # other string escapes its quote.
                out.append(text[index:index + 2])
                index += 2
                continue
            if hash_only and text[index] == "\n" and len(closing) == 1:
                # A YAML, TOML or shell string opens and closes on its own line, as `strip_hash` reads it, so a
                # quote left open by a mistake swallows no later comment.
                closing = None
                out.append(text[index])
                index += 1
                continue
            out.append(text[index])
            index += 1
            continue
        if triples and text.startswith(('"""', "'''"), index):
            closing = text[index:index + 3]
            out.append(closing)
            index += 3
            continue
        if block_comment and text.startswith(block_comment, index):
            end = "-->" if block_comment == "<!--" else "*/"
            close = text.find(end, index + len(block_comment))
            index = size if close < 0 else close + len(end)
            out.append(" ")
            continue
        if line_comment and text.startswith(line_comment, index) and (
                not hash_only or opens_hash_comment(text, index)):
            end = text.find("\n", index)
            index = size if end < 0 else end
            continue
        if text[index] in quotes and (not hash_only or opens_quote(text, index)):
            closing = text[index]
            out.append(closing)
            index += 1
            continue
        out.append(text[index])
        index += 1
    return "".join(out)


def opens_quote(text, index):
    """Whether the quote at `index` opens a string in a YAML, TOML or shell line, rather than sitting in a word.

    A quote opens a string after `:`, `,`, `[`, `{`, `(`, `-`, `=` or whitespace, and at the start of a line. An
    apostrophe inside a word, as in `name: Check the host's files`, is just a character, so it opens nothing and
    the `#` of a later line is still read as a comment.
    """
    before = text[text.rfind("\n", 0, index) + 1:index]
    return not before or before[-1] in ":,[{(-=" or before[-1].isspace()


def opens_hash_comment(text, index):
    """Whether the `#` at `index` begins a comment, rather than sitting inside a token such as a URL's fragment.

    A `#` begins a comment at the start of a line, after whitespace, or after `:` and `-`. Inside a token, such
    as `https://example.com/#host`, it is part of the token, so the name after it is read.
    """
    before = text[text.rfind("\n", 0, index) + 1:index]
    return (not before.strip() or before.rstrip()[-1] in ":-" or index + 1 >= len(text)
            or (index > 0 and text[index - 1].isspace()))


def without_comments(path, text):
    """A file's text with its comments dropped. A file with no comment syntax is read as it is."""
    kind = lexer(path)
    if kind == "plain":
        return text
    line_comment, block_comment, quotes, triples = COMMENTS[kind]
    return strip_comments(text, line_comment, block_comment, quotes, triples, hash_only=line_comment == "#")


def runtime_files(files):
    """The tracked runtime files: source and configuration, not tests, docs, history or build output."""
    return sorted(path for path in files
                  if RUNTIME.search(path)
                  and not any(part in OUTSIDE for part in path.split("/"))
                  and not HISTORY.search(path)
                  and path != ALLOWLIST)


def allowlist(text):
    """The allowlist: `path -> names`, and what is wrong with the file itself.

    A group names the task that removes its names, `Task#<issue>`, with the release it goes in, so an entry
    never outlives the work that excuses it.
    """
    try:
        document = json.loads(text)
    except ValueError:
        return {}, [f"{ALLOWLIST}: not JSON"]
    if not isinstance(document, dict):
        return {}, [f"{ALLOWLIST}: not a JSON object"]
    removals = document.get("removeIn") or {}
    groups = document.get("allowed") or {}
    if not isinstance(removals, dict):
        return {}, [f"{ALLOWLIST}: `removeIn` is not an object"]
    if not isinstance(groups, dict):
        return {}, [f"{ALLOWLIST}: `allowed` is not an object"]
    allowed, problems = {}, []
    for task, files in groups.items():
        if not isinstance(removals.get(task), str) or not removals[task].strip():
            problems.append(f"{ALLOWLIST}: `{task}` has no `removeIn`, so its names never leave")
        if not isinstance(files, dict):
            problems.append(f"{ALLOWLIST}: `{task}` is not an object")
            continue
        for path, names in files.items():
            if not isinstance(names, list) or any(not isinstance(name, str) or not TOKEN.fullmatch(name)
                                                  for name in names):
                problems.append(f"{ALLOWLIST}: `{path}` in `{task}` holds a name that is not a product name")
                continue
            allowed.setdefault(path, set()).update(name.lower() for name in names)
    return allowed, problems


def scan(files, texts, allowlist_text=""):
    """Every finding in `files`, whose text is in `texts`, against the allowlist.

    `files` is every tracked path, so an allowlist entry for a file that has left the tree is caught. A
    finding says whether the name is in the runtime code or in the path, and the line where a line has it.
    """
    allowed, out = {}, []
    if allowlist_text:
        allowed, problems = allowlist(allowlist_text)
        out.extend(problems)
    elif files:
        out.append(f"{ALLOWLIST}: none, so the brand guard has no allowlist")
    found = {}
    for path in runtime_files(files):
        for match in TOKEN.finditer(path):
            found.setdefault(path, {}).setdefault(match.group(0).lower(), "its path")
        text = texts.get(path)
        if text is None:
            continue
        for number, line in enumerate(without_comments(path, text).splitlines(), 1):
            for match in TOKEN.finditer(line):
                found.setdefault(path, {}).setdefault(match.group(0).lower(),
                                                      f"its runtime code at line {number}")
    for path in sorted(found):
        for name, where in sorted(found[path].items()):
            if name not in allowed.get(path, set()):
                out.append(f"{path}: `{name}`, a product name this repository carries in {where}")
    for path in sorted(allowed):
        if path not in files:
            out.append(f"{ALLOWLIST}: `{path}` is named, but the tree has no such file")
            continue
        for name in sorted(allowed[path] - set(found.get(path, ()))):
            out.append(f"{ALLOWLIST}: `{path}` allows `{name}`, which the file no longer writes")
    return out


def tracked(root):
    """The paths git tracks under `root`."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True)
    if listed.returncode:
        raise SystemExit(f"brand-guard: cannot list the tree: {listed.stderr.strip()}")
    return sorted(path for path in listed.stdout.split("\0") if path)


def check(root):
    """The tree's findings, reading every tracked file that the check needs."""
    files = tracked(root)
    if ALLOWLIST not in files and (root / ALLOWLIST).is_file():
        files = sorted([*files, ALLOWLIST])
    needed = runtime_files(files) + ([ALLOWLIST] if ALLOWLIST in files else [])
    texts = {}
    for path in needed:
        try:
            texts[path] = (root / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return scan(files, texts, texts.get(ALLOWLIST, ""))


def self_test():
    """Prove the check fails on a planted name, a planted path and a stale allowlist entry, and passes a comment.

    A guard that cannot fail proves nothing, so the CI job runs this first and the tree after it.
    """
    clean = '{"removeIn": {}, "allowed": {}}'
    name, other = NAMES[1], COMPACT
    listed = json.dumps({"removeIn": {"example#1": "1.0.0"},
                         "allowed": {"example#1": {"scripts/host.py": [name]}}})
    proofs = [
        ("a planted name", {"scripts/host.py": f"{name} = 1\n"}, clean, "in its runtime code"),
        ("a planted name in a workflow", {".github/workflows/ci.yml": f"run: echo {name}\n"}, clean,
         "in its runtime code"),
        ("a planted path", {f"scripts/{other}_host.py": "HOST = 1\n"}, clean, "in its path"),
        ("a stale allowlist entry", {"scripts/host.py": "HOST = 1\n"}, listed,
         "which the file no longer writes"),
    ]
    for what, sources, allow, expected in proofs:
        files = {**sources, ALLOWLIST: allow}
        if not any(expected in finding for finding in scan(sorted(files), sources, allow)):
            print(f"brand-guard: the self-test let {what} pass", file=sys.stderr)
            return 1
    if scan(sorted({"scripts/host.py": "", ALLOWLIST: clean}),
            {"scripts/host.py": f"# the {name} mascot\nHOST = 1\n"}, clean):
        print("brand-guard: the self-test failed a name in a comment", file=sys.stderr)
        return 1
    print("brand-guard: --self-test failed the planted name, the planted path and the stale allowlist entry, "
          "and passed a name in a comment, as it must")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail when the runtime code names another product.")
    parser.add_argument("--self-test", action="store_true",
                       help="prove the check fails on a planted name, a planted path and a stale allowlist entry")
    parser.add_argument("--root", default=str(ROOT), help="the tree to read (default: this repository)")
    arguments = parser.parse_args(argv)
    if arguments.self_test:
        return self_test()
    root = Path(arguments.root)
    found = check(root)
    if found:
        for finding in found:
            print(f"brand-guard: {finding}", file=sys.stderr)
        print("brand-guard: the lines above name another product; use a neutral name, or a setting that names "
              "a deployment", file=sys.stderr)
        return 1
    print(f"brand-guard: ok: {len(runtime_files(tracked(root)))} runtime files name no other product")
    return 0


if __name__ == "__main__":
    sys.exit(main())
