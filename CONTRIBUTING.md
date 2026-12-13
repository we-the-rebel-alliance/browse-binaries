# Contributing

browse-binaries holds the browse CLI's released tarballs, mirrored for browse-plugin's four targets. Read
[AGENTS.md](AGENTS.md) first: it says what the repository holds, how a version is mirrored, and the rules that keep
the bytes the vendor's.

## Before a pull request

You need Python 3 and `git`. There is no compiler, no Node and no package to install. These are the checks CI runs:

```bash
python3 -m unittest discover -s tests -v

python3 scripts/brand_guard.py --self-test
python3 scripts/brand_guard.py

python3 -m venv .venv
.venv/bin/pip install -r docs/requirements.txt
.venv/bin/mkdocs build --strict
```

`mkdocs build --strict` treats a warning as a failure, so a relative link to a missing page stops a pull request
before CI does. `mkdocs serve` previews the site while you write.

CI also runs the brand guard. `scripts/brand_guard.py` reads every tracked runtime file with its comments dropped,
and fails on any product name `scripts/brand-allowlist.json` does not hold; `--self-test` proves it fails on a
planted name, a planted path and a stale allowlist entry. And CI runs actionlint 1.7.12 over `.github/workflows/`,
through the organisation's reusable workflow; `.github/actionlint.yaml` names the runner labels for a local run. It
also runs the organisation's repository standards checker through `reusable-repository-check.yml` at `@master`
(Decision 0058), which checks the README section order and managed header, the `AGENTS.md` baseline, `CODEOWNERS`,
the MkDocs pins, the action pins, the runner labels and the house style.

The organisation's [SECURITY.md](https://github.com/we-the-rebel-alliance/.github/blob/master/SECURITY.md) says how to
report a vulnerability privately. Report a problem with this repository's assets or with the values it records there;
a problem in browse itself belongs to [its vendor](https://github.com/anomalyco/browse).

## The docs

The pages are Markdown in `docs/`, and `mkdocs.yml` holds the navigation and the theme. A page in the `nav` with no
file fails the strict build, and a page on disk that the `nav` does not name is not in the navigation. Write in
British English, spell "licence" with a c, and avoid em dashes.

## A release

Only the owner publishes a version, by dispatching the `release` workflow on `master`:
[Mirroring a release](docs/development/mirroring-a-release.md). A pull request may carry the release table's rows and
the version's values, and it waits for the owner to dispatch the workflow. Never tag, publish, attach an asset or
dispatch a real release of your own.

## A pull request

- One change per pull request.
- Conventional commits: `docs:`, `ci:` or `fix:`.
- The body says what changed, why, and the exact checks you ran.
- A new or changed page is linked from the page that should reach it, and the strict build is green.
