# AGENTS.md: browse-binaries

For agents working in this repository. Read it fully before changing anything. The repository follows
[the repository style](https://github.com/we-the-rebel-alliance/principles/blob/master/how-we-work/repository-style.md);
where this file is silent, it decides.

## What this repository is

browse-binaries holds the browse CLI's released tarballs, mirrored for the four platforms
[browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin) runs on: macOS arm64 and x64, and Linux arm64
and x64 on glibc. Each release is the upstream tarball of one browse version, byte for byte, under this repository's
own tag, with the size and SHA-256 of every asset written down. It is not a build of browse and carries no product
source: the repository holds Markdown, the MkDocs site, the tests that guard the workflows, and the script the
`release` workflow runs.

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
.github/              actionlint.yaml and the workflows
.github/workflows/    ci.yml, docs.yml and release.yml
scripts/              release.py (which the release workflow runs), check_upstream.py (which checks and bumps the recorded release) and brand_guard.py (which the `brand` job runs)
CHANGELOG.md          one section per mirrored release, newest first
mkdocs.yml            the site's navigation and theme
```

## Commands

| Command | Does |
|---|---|
| `python3 scripts/check_upstream.py check` | compares the newest recorded release in `docs/reference/releases.md` with the live upstream channel manifest (`--fail-if-outdated` exits 2 when behind) |
| `python3 scripts/check_upstream.py bump --dry-run` | downloads and checks the four upstream tarballs for the channel's current version and prints the new release table and changelog section without writing files |
| `python3 scripts/brand_guard.py` | reads every tracked runtime file with its comments dropped, and fails on any product name `scripts/brand-allowlist.json` does not hold |
| `python3 scripts/brand_guard.py --self-test` | proves the guard fails on a planted name, a planted path and a stale allowlist entry, and passes a name in a comment |
| `python3 -m unittest discover -s tests -v` | the guards on the workflows and on the repository's files: the reusable workflows are pinned, except the repository checker which follows `@master`, and the `ci` job needs every other job, the README and the docs state the contract, the changelog has a section per release, and `.github/CODEOWNERS` is the maintainers' one line |
| `python3 -m venv .venv` | creates the docs toolchain's virtual environment |
| `.venv/bin/pip install -r docs/requirements.txt` | installs the pinned MkDocs and plugins |
| `.venv/bin/mkdocs build --strict` | builds the site; a warning, a broken link or an unknown reference fails it |
| `.venv/bin/mkdocs serve` | previews the site at <http://127.0.0.1:8000> |

CI runs the tests, the docs build, actionlint, the repository standards checker and the brand guard, and nothing else:
there is no code to compile and no package to publish. The docs, actionlint and repo-check jobs call the
organisation's reusable workflows; `repo-check` follows `@master`, protected in `.github` by its own required `ci`
check (Decision 0058), and `ci` here needs `tests`, `docs`, `actionlint`, `repo-check` and `brand`.

## Mirroring a release

The procedure is [Mirroring a release](docs/development/mirroring-a-release.md); follow it, and keep that page and
the release table true rather than writing a second copy here.

The `release` workflow is the only way a version is published. It resolves the four values, downloads and checks each
tarball, renames it after the target, writes `SHA256SUMS`, and creates the tag and the Release on `master`. It never
replaces an existing tag or asset. A dispatch with `dry_run` does the checks and publishes nothing; an agent proves a
change with that dry run and stops there, and the owner runs the real dispatch.

A tarball that fails a check is downloaded again, never repaired. A version's values come from that version alone:
never guess one, and never take one from another release.

## Rules

1. **The bytes are the vendor's.** No rebuild, no repack and no edit, and no added or removed path. A mirror change
   is a download, a check and a rename, nothing else.
2. **A tag is not reused.** The owner runs the `release` workflow once the pull request merged and its checks passed.
3. **The release table is the record.** `docs/reference/releases.md` holds the size and SHA-256 of every published
   asset, and `CHANGELOG.md` says what each version brought. browse-plugin records the same values, so a mirrored
   version moves both pins in the same window.
4. **The strict build holds the site.** `mkdocs build --strict` fails on a relative link to a missing page and on an
   unknown reference, so a page never merges broken.
5. **Every job runs on the public runner,** `boxd-public`. The organisation's reusable workflows are pinned to the
   reviewed commit, every action in our own workflows is pinned by commit, and the Pages deploy runs only from a
   push to `master`. The `repo-check` job follows `@master`, and `.github` protects that workflow with its own
   required `ci` check (Decision 0058). The `ci` job is the one required check. [CI](docs/development/ci.md) has the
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
- A release pull request waits for the owner. Never tag, publish, upload an asset or dispatch a real release of your
  own.

## Forbidden

- Repacking, rebuilding or editing a tarball, or attaching one whose size or SHA-256 is not the recorded value.
- Publishing a release or a tag by any route other than the `release` workflow, or deploying the site by hand.
- Committing `site/`, the build output.
- Taking a value from another version, or from the channel once it has moved past the version being mirrored.

<!-- org-baseline:start -->
## Organisation baseline

- **House style:** British English, short sentences, zero contractions and zero em or en dashes in prose.
- **Brand neutrality:** standalone platforms, services, plugins and contracts never name a client brand.
- **Pull requests:** branch from `master`, keep one concern per pull request and pass `ci` before merge.
- **No direct pushes or unapproved tags:** never push directly to `master` and never tag a release without approval.
- **Secrets:** never commit, log or print credentials, tokens or private keys.
- **Standards:** [repository-style.md](https://github.com/we-the-rebel-alliance/principles/blob/master/how-we-work/repository-style.md).
<!-- org-baseline:end -->
