# CI

Three workflows, all on our public runner, `boxd-public`.

## `ci.yml`

- `docs` installs `docs/requirements.txt` and builds the site with `mkdocs build --strict`, on every pull request
  and on a push to the default branch.
- `workflows` runs the tests in `tests/`, which hold the guard on the docs workflow's deploy, the release workflow's
  guards, and the rule that keeps the `ci` job needing every other job.
- `ci` needs `docs` and `workflows` and is the one required check on the default branch. It passes only when each of
  them passed.

## `docs.yml`

On a push to the default branch, `docs.yml` builds the site again and publishes it to GitHub Pages at
<https://we-the-rebel-alliance.github.io/browse-binaries/>. Pages is a repository setting, and the master turns it on.

The `deploy` job carries its own guard, so a pull request builds the site and stops, a manual run on another branch
builds and stops, and only a push to the default branch publishes:

```yaml
if: github.event_name == 'push' && (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/master')
```

The build runs on every trigger.

## `release.yml`

`release.yml` is a manual dispatch, never a pull request trigger. Its `mirror` job runs `scripts/release.py prepare`
with a read-only token: it downloads the four upstream tarballs, checks each by size and SHA-256, names them after the
target and writes `SHA256SUMS`. Its `publish` job holds `contents: write`, runs only on the default branch and
only when `dry_run` is false, and creates the tag and the Release. A dispatch with `dry_run` stops after `mirror`,
so it can run on a branch. [Mirroring a release](mirroring-a-release.md) has the procedure.

## Locally

CI runs the same commands:

```bash
python3 -m unittest discover -s tests -v

python3 -m venv .venv
.venv/bin/pip install -r docs/requirements.txt
.venv/bin/mkdocs build --strict
```

`mkdocs build --strict` treats a warning as a failure: a relative link to a missing page and an unknown reference
both stop the build, so a page never merges broken.

The release workflow's script runs locally too; its `prepare` is the dry run, and it downloads about 235 MB for
v0.0.15:

```bash
python3 scripts/release.py prepare --version 0.0.15 --output-dir dist
```
