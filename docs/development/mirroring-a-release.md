# Mirroring a release

A mirror release copies one upstream browse release, without a rebuild. The `release` workflow does it, and it is the
only way: it reads the version's values, downloads the four tarballs, checks each by size and SHA-256, renames them,
writes `SHA256SUMS`, and creates the tag and the Release. A version is published once; the workflow never replaces an
existing tag or asset. Only the owner runs a real dispatch; an agent runs the dry run and stops there.

```mermaid
flowchart LR
  A[workflow_dispatch with the version] --> B[The channel, or browse-plugin's pin]
  B --> C[Four tarballs]
  C --> D[Check size and SHA-256]
  D --> E[Write SHA256SUMS]
  E --> F[Tag v-version and Release]
  F --> G[Release reference]
  F --> H[browse-plugin's pin]
```

## 1. Choose the version and read its values

Mirror the version browse-plugin moves to. Check whether the upstream channel has moved ahead of the newest recorded
release:

```bash
python3 scripts/check_upstream.py check --fail-if-outdated
```

The workflow reads a version's values from one of two places, and it chooses:

- the upstream channel manifest at <https://anoma.ly/release/browse/cli/stable.json>, while it names the version;
- browse-plugin's `manifest/browse.json`, once the channel has moved on.

Both are read over https, and so is every tarball: a URL of another scheme is refused, and so is a redirect that
leaves https. An upstream asset is one plain file name, because the download is written under it.

A version that neither names is not mirrored: the workflow stops and says which version each holds. Do not take a value
from another version or guess one. The four values are the upstream tarball's path, its size in bytes and its SHA-256,
for each target on [Upstream](../reference/upstream.md).

## 2. Dry run it

A dispatch with `dry_run` true downloads, checks and names the four tarballs, prints their names, sizes and SHA-256s,
and stops. It creates no tag and no Release, so it can run on a branch:

```bash
gh workflow run release.yml \
  --repo we-the-rebel-alliance/browse-binaries \
  --ref <branch> \
  -f version=0.3.1 \
  -f dry_run=true
```

The same code runs locally, which is how a change to the workflow is proved before it merges:

```bash
python3 scripts/release.py prepare --version 0.3.1 --output-dir dist
```

It writes the four assets and `dist/SHA256SUMS`, one `<sha256>  <asset>` line for each. Compare the values with the
upstream ones before going further.

## 3. Record it on Releases

Add the version heading and the four rows of size and SHA-256 to [Releases](../reference/releases.md), and a section
that says what the version brought to
[CHANGELOG.md](https://github.com/we-the-rebel-alliance/browse-binaries/blob/master/CHANGELOG.md). `scripts/check_upstream.py bump`
downloads, checks and writes both sections for the channel's current version (pass `--dry-run` to preview first):

```bash
python3 scripts/check_upstream.py bump --version 0.3.1
```

Merge that pull request. The `docs` job builds the site strictly and `ci` must pass, so the Release is cut from a
`master` commit that already records it.

## 4. Publish it

Dispatch the workflow on `master` with the version, without its `v` (`0.3.1`, not `v0.3.1`):

```bash
gh workflow run release.yml \
  --repo we-the-rebel-alliance/browse-binaries \
  --ref master \
  -f version=0.3.1
```

The workflow then:

1. resolves the four values again, and downloads each tarball under its upstream name;
2. checks its size and SHA-256, and downloads it again, never repairs it, if either differs;
3. renames it to `browse-<target>-<version>.tgz`, with no repack;
4. writes `SHA256SUMS`, one line for each of the four assets;
5. checks the prepared files against `SHA256SUMS` with `sha256sum -c SHA256SUMS`, and checks them again the same way
   after the upload, before anything is published;
6. checks that neither the tag `v<version>` nor its Release exists, creates both at the `master` commit the run read,
   and attaches the four tarballs and `SHA256SUMS`.

Only a run on `master` publishes: a real dispatch on any other branch fails before it downloads anything. A tag or a
Release that already exists stops the run before anything is written, so a version is never published twice.

## 5. Check the Release

Read the assets back and compare their names and sizes with the prepared files:

```bash
gh release view "v0.3.1" --repo we-the-rebel-alliance/browse-binaries --json assets
```

The Release carries `SHA256SUMS` beside the four tarballs. Its tag points at a `master` commit whose CI passed.

## 6. Move browse-plugin's pin

browse-plugin records the same tarballs in its own `manifest/browse.json`, at the upstream paths. Its pin moves in a
pull request there, so the plugin and the mirror name the same release in the same change window.
