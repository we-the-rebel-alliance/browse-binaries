# AGENTS.md: browse-binaries

For agents working in this repository. Read it fully before changing anything. The repository follows
[the repository style](https://github.com/we-the-rebel-alliance/principles/blob/master/how-we-work/repository-style.md);
where this file is silent, it decides.

## What this repository is

browse-binaries holds the browse CLI's released tarballs, mirrored for the four platforms
[browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin) runs on: macOS arm64 and x64, and Linux arm64
and x64 on glibc. Each release is the upstream tarball of one browse version, byte for byte, under this repository's
own tag, with the size and SHA-256 of every asset written down. It is not a build of browse and carries no source:
the repository holds Markdown, the MkDocs site and the tests that guard the workflows.

## Names

| Thing | Value |
|---|---|
| Repository | `browse-binaries` |
| Tag | `v<version>`, the upstream browse version |
| Assets | `browse-<target>-<version>.tgz`, one for each of the four targets |
| Targets | `darwin-arm64`, `darwin-x64`, `linux-arm64-gnu`, `linux-x64-gnu` |
| Upstream | `anomalyco/browse`, with its channel manifest at <https://anoma.ly/release/browse/cli/stable.json> |
| Pin | browse-plugin's `manifest/browse.json`, which records the same archive and binary values |

## Layout

```
docs/                 the MkDocs site, published to GitHub Pages
docs/getting-started/ installation and the first commands
docs/guides/          verify a download, pin a tarball
docs/reference/       the contract, the releases with the size and SHA-256 of every asset, and the upstream names
docs/development/     mirroring a release, and CI
tests/                the guards on the workflows and on the repository's files
.github/workflows/    ci.yml and docs.yml
mkdocs.yml            the site's navigation and theme
```

## Commands

| Command | Does |
|---|---|
| `python3 -m unittest discover -s tests -v` | the guards on the workflows and on the repository's files: the Pages deploy runs only on a push to `main`, `ci` needs every other job, the README and the docs state the contract, and the three policy files are present |
| `python3 -m venv .venv` | creates the docs toolchain's virtual environment |
| `.venv/bin/pip install -r docs/requirements.txt` | installs the pinned MkDocs and plugins |
| `.venv/bin/mkdocs build --strict` | builds the site; a warning, a broken link or an unknown reference fails it |
| `.venv/bin/mkdocs serve` | previews the site at <http://127.0.0.1:8000> |

CI runs the tests and the docs build, and nothing else: there is no code to compile and no package to publish. Its
one required check is `ci`, which needs `docs` and `workflows` and passes only when both passed.

## Mirroring a release

The procedure is [Mirroring a release](docs/development/mirroring-a-release.md); follow it, and keep that page and
the release table true rather than writing a second copy here. In short:

1. Read the version and the four values, from the upstream channel manifest while it names the version, or from
   browse-plugin's `manifest/browse.json` once the channel has moved on.
2. Download the four tarballs from the upstream paths.
3. Check each tarball's size and SHA-256 before renaming it.
4. Rename only, after the target: `opencode-browse-<upstream-target>-<version>.tgz` becomes
   `browse-<target>-<version>.tgz`. Never repack and never edit an archive.
5. Update `docs/reference/releases.md`: the version heading and the four rows of the table.
6. The tag and the release are the owner's, on a `main` commit whose CI passed: `gh release create` with the four
   tarballs. An agent prepares the change and stops there.

A tarball that fails a check is downloaded again, never repaired. A version's values come from that version alone:
never guess one, and never take one from another release.

## Rules

1. **The bytes are the vendor's.** No rebuild, no repack and no edit, and no added or removed path. A mirror change
   is a download, a check and a rename, nothing else.
2. **A tag is not reused.** The owner cuts it once the pull request merged and its checks passed.
3. **The release table is the record.** `docs/reference/releases.md` holds the size and SHA-256 of every published
   asset. browse-plugin records the same values, so a mirrored version moves both pins in the same window.
4. **The strict build holds the site.** `mkdocs build --strict` fails on a relative link to a missing page and on an
   unknown reference, so a page never merges broken.
5. **Every job runs on the public runner,** `boxd-public`, and every action is pinned by commit. The `ci` job is the
   one required check, and the Pages deploy runs only from a push to `main`. [CI](docs/development/ci.md) has the
   detail.
6. **No secrets.** The repository holds no credential, no token and no account.
7. **One truth.** The upstream names and the archive's contents are on
   [Upstream](docs/reference/upstream.md); the procedure is on [Mirroring a release](docs/development/mirroring-a-release.md);
   the values are on [Releases](docs/reference/releases.md). Link to them, never copy them into another page.
8. **British English, no contractions, no em dashes.** The product names are lowercase where the standard says so.

## Pull requests

- One change per pull request. A version's rows in the release table travel with the change that names it.
- Conventional commits: `docs:`, `ci:` or `fix:`.
- The body says what changed, why, and the checks you ran.
- A release pull request waits for the owner. Never tag, publish or upload an asset of your own.

## Forbidden

- Repacking, rebuilding or editing a tarball, or attaching one whose size or SHA-256 is not the recorded value.
- Publishing a release or a tag, or deploying the site by hand.
- Committing `site/`, the build output.
- Taking a value from another version, or from the channel once it has moved past the version being mirrored.
