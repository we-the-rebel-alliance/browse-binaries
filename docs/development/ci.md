# CI

Two workflows, both on our public runner, `boxd-public`.

## `ci.yml`

- `docs` installs `docs/requirements.txt` and builds the site with `mkdocs build --strict`, on every pull request
  and on a push to `main`.
- `ci` needs `docs` and is the one required check on `main`. It passes only when `docs` passed.

## `docs.yml`

On a push to `main`, `docs.yml` builds the site again and publishes it to GitHub Pages at
<https://we-the-rebel-alliance.github.io/browse-binaries/>. Pages is a repository setting, and the master turns it on.

## Locally

CI runs the same commands:

```bash
python3 -m venv .venv
.venv/bin/pip install -r docs/requirements.txt
.venv/bin/mkdocs build --strict
```

`mkdocs build --strict` treats a warning as a failure: a page missing from the navigation, a broken relative link and
an unknown reference all stop the build, so the site never merges in a worse state than it was.
