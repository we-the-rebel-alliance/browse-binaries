# CI

Four workflows. Every job runs on our public runner, `boxd-public`, which the organisation's decisions name
directly. `ci.yml` and `docs.yml` do not carry their own copy of the docs build, of actionlint or of the repository
standards check: they call the organisation's reusable workflows. `docs` and `actionlint` pin the reviewed commit
`d4ae29804df00b27eacbb1acc3490d5416725e0d` of [we-the-rebel-alliance/.github](https://github.com/we-the-rebel-alliance/.github);
`repo-check` follows `@master`, whose workflow `.github` protects with its own required `ci` check (Decision 0058).

## `ci.yml`

- `tests` runs the tests in `tests/`, which hold the guards on the workflows and on the repository's files.
- `docs` calls `reusable-docs.yml`: it installs `docs/requirements.txt` and builds the site with
  `mkdocs build --strict`, on every pull request, every push to `master` and every merge queue run.
- `actionlint` calls `reusable-actionlint.yml`: actionlint 1.7.12 checks every workflow, with the organisation's
  runner labels.
- `repo-check` calls `reusable-repository-check.yml` at `@master` with `kind: tool`: it runs the organisation's
  repository standards checker over the checkout (Decision 0058), covering the README section order, the managed
  header, the `AGENTS.md` baseline, `CODEOWNERS`, the MkDocs OpenMono pins, the action pins, the runner labels and
  the house style.
- `brand` runs `python3 scripts/brand_guard.py --self-test`, which proves the guard fails on a planted name, a
  planted path and a stale allowlist entry, and then `python3 scripts/brand_guard.py`, which reads every tracked
  runtime file with its comments dropped and fails on a product name `scripts/brand-allowlist.json` does not hold
  (principles#169, Principle 4.5).
- `ci` needs `tests`, `docs`, `actionlint`, `repo-check` and `brand`, runs with `if: always()`, and is the one
  required check on `master`. It passes only when all five passed, so a failed, cancelled or skipped job fails the
  check too.

The triggers are `pull_request`, a push to `master` and `merge_group:`, so the merge queue waits for the same gate.
One concurrency group cancels a superseded pull request run and never a push to `master`.

## `docs.yml`

On a push to `master`, and on a manual run, `docs.yml` calls `reusable-docs-publish.yml`, which builds the site,
runs `configure-pages` and `upload-pages-artifact`, and deploys it to GitHub Pages at
<https://we-the-rebel-alliance.github.io/browse-binaries/>. The reusable workflow's deploy job carries the guard,
so a manual run on another branch builds and stops, and only a push to `master` publishes. Pages is a repository
setting, and the master turns it on.

The pinned commit carries `NODE_EXTRA_CA_CERTS: /etc/ssl/certs/ca-certificates.crt`, which the workflow sets for
every step. `boxd-public` intercepts TLS, and Node trusts only its bundled roots, so without it `configure-pages`
fails with `self-signed certificate in certificate chain` and nothing publishes. That setting arrived after
`494b060`, a commit this repository pinned earlier, so the pin never returns to it.

## `release.yml`

`release.yml` is a manual dispatch, never a pull request trigger. Its `mirror` job runs `scripts/release.py prepare`
with a read-only token: it downloads the four upstream tarballs, checks each by size and SHA-256, names them after the
target and writes `SHA256SUMS`. Both jobs then check the prepared files against `SHA256SUMS` with
`sha256sum -c SHA256SUMS`: `mirror` before it uploads them, and `publish` again as it downloads them. Its `publish`
job holds `contents: write`, runs only on `master` and only when `dry_run` is false, and creates the tag and the
Release. A dispatch with `dry_run` stops after `mirror`, so it can run on a branch.
[Mirroring a release](mirroring-a-release.md) has the procedure.

## Locally

CI runs the same commands:

```bash
python3 -m unittest discover -s tests -v

python3 scripts/brand_guard.py --self-test
python3 scripts/brand_guard.py

python3 -m venv .venv
.venv/bin/pip install -r docs/requirements.txt
.venv/bin/mkdocs build --strict
```

`mkdocs build --strict` treats a warning as a failure: a relative link to a missing page and an unknown reference
both stop the build, so a page never merges broken.

The `actionlint` job pins actionlint 1.7.12 and reads the organisation's runner labels. `.github/actionlint.yaml`
holds the same four labels for a local run.

The `repo-check` job runs the organisation's checker over the checkout; it is the same check as the local one, and
it follows `@master` rather than a reviewed commit (Decision 0058):

```bash
python3 .org-github/scripts/repo-check --local --root . --repo browse-binaries --kind tool --public true --default-branch master
```

The release workflow's script runs locally too; its `prepare` is the dry run, and it downloads about 15 MB for
v0.4.0:

```bash
python3 scripts/release.py prepare --version 0.4.0 --output-dir dist
```
