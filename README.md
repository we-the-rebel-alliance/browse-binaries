# browse-binaries

<div align="center">

[![CI](https://github.com/we-the-rebel-alliance/browse-binaries/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/we-the-rebel-alliance/browse-binaries/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-mkdocs%20material-blue.svg?logo=materialformkdocs&logoColor=white)](https://we-the-rebel-alliance.github.io/browse-binaries/)
[![Release](https://img.shields.io/github/v/release/we-the-rebel-alliance/browse-binaries?logo=github)](https://github.com/we-the-rebel-alliance/browse-binaries/releases)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-yellow.svg)](LICENSE)

</div>

The browse CLI's released tarballs, mirrored for the platforms
[browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin) runs on: macOS arm64 and x64, and Linux arm64
and x64 on glibc. Each release holds the upstream tarballs byte for byte under our own tag, so the bytes a build pins
by size and SHA-256 are available from this organisation as well as from the vendor.

## What it does

- **Download the CLI for your target:** macOS arm64 or x64, Linux arm64 or x64, one tarball each.
- **Check a download by size and SHA-256**, against the values recorded here and in browse-plugin's pin.
- **Pin a version by tag:** `v0.0.15` is browse 0.0.15, and the bytes are the upstream release's, unchanged.
- **Trace a release to its upstream:** the upstream target, asset name and licence are recorded for every one.
- **Read the archive before you run it:** three files and no install script.

## Highlights

- **Byte for byte:** no rebuild and no repack, so the vendor's hashes and ours are the same.
- **Pinned by tag:** a version is a tag, never a channel, and a tag is not reused.
- **Published by its own workflow:** one dispatch mirrors a version, checks every byte against the upstream size and
  SHA-256, and never replaces a release.
- **Four targets per release:** macOS arm64 and x64, Linux arm64 and x64, all glibc.
- **Checked on every pull request:** the documentation site builds with `--strict`.
- **A verification guide:** the size, the SHA-256 and the archive contents, with a command for macOS and for Linux.
- **The release browse-plugin pins:** the same bytes it records in its `manifest/browse.json`.

## 30-second start

```bash
version=0.0.15
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"
curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/v${version}/${name}"
printf '%s  %s\n' "282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4" "$name" | sha256sum -c -
tar -xzf "$name"
./package/bin/browse --version
```

The last command prints `0.0.15`. For macOS, replace `linux-x64-gnu` with `darwin-arm64` or `darwin-x64`, and the
hash with the one on [Releases](docs/reference/releases.md); use `shasum -a 256 -c` in place of `sha256sum -c`.

## Documentation

| Section | Pages |
|---|---|
| Getting started | [Installation](docs/getting-started/installation.md), [Quick start](docs/getting-started/quickstart.md) |
| Guides | [Verify a download](docs/guides/verify-a-download.md), [Pin a tarball](docs/guides/pin-a-tarball.md) |
| Reference | [Releases](docs/reference/releases.md), [Upstream](docs/reference/upstream.md) |
| Development | [Mirroring a release](docs/development/mirroring-a-release.md), [CI](docs/development/ci.md) |

The site is published at <https://we-the-rebel-alliance.github.io/browse-binaries/>.

## Development

The repository holds no product source. Its checks are the documentation site, built strictly, and the workflows'
guards; CI runs the same commands:

```bash
python3 -m unittest discover -s tests -v

python3 -m venv .venv
.venv/bin/pip install -r docs/requirements.txt
.venv/bin/mkdocs build --strict
```

`mkdocs serve` previews the site while you write. The pages are Markdown in `docs/`, and `mkdocs.yml` holds the
navigation and the theme. Read [CONTRIBUTING.md](CONTRIBUTING.md) before a pull request; it has the checks and the
rules.

## Release

A release is a tag `v<version>`, named for the upstream browse version, with the four tarballs
`browse-<target>-<version>.tgz` and `SHA256SUMS` attached. The `release` workflow creates it: it downloads each
tarball, checks its size and SHA-256, writes `SHA256SUMS` and publishes the tag and the Release, and it never
replaces one. Only the owner runs it. [Mirroring a release](docs/development/mirroring-a-release.md) has the
procedure, including the dry run and the update to [the release reference](docs/reference/releases.md).

## Licence

MIT. The tarballs are the upstream project's build, copyright (c) 2025 opencode, and each one carries the licence as
`package/LICENSE`; the licence of this repository is in [LICENSE](LICENSE).
