# Contract

What this repository is for, what it is not for, what it publishes, what it consumes and who runs it. The
[repository style](https://github.com/we-the-rebel-alliance/principles/blob/master/how-we-work/repository-style.md#the-contract)
asks every repository to state the same five lines; this page is the full version, and the README has it in brief.

- **For:** the builds and people that need the browse CLI's released bytes from this organisation, for the four
  targets [browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin) runs on: macOS arm64 and x64, and
  Linux arm64 and x64 on glibc.

  Each release carries the upstream tarball of one browse version, byte for byte, under this repository's own tag,
  with the size and SHA-256 of every asset written down. The bytes are the ones browse-plugin's pin records, so a
  build that checks a size and a hash gets the same binary from either source.

- **Not for:** building browse, holding its source, or installing the plugin.

  - The CLI is Anomaly's, built and published at [anomalyco/browse](https://github.com/anomalyco/browse), with its
    channel manifest at <https://anoma.ly/release/browse/cli/stable.json>. This repository never rebuilds, repacks or
    edits a tarball.
  - [browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin) installs the CLI and holds the pin in its
    `manifest/browse.json`. This repository publishes no plugin and no package.

- **Publishes:** one GitHub Release for each mirrored browse version, tagged `v<version>`, where the version is the
  upstream browse CLI version. A release carries four tarballs, one for each target:

  - `browse-darwin-arm64-<version>.tgz` for macOS arm64;
  - `browse-darwin-x64-<version>.tgz` for macOS x64;
  - `browse-linux-arm64-gnu-<version>.tgz` for Linux arm64 on glibc;
  - `browse-linux-x64-gnu-<version>.tgz` for Linux x64 on glibc.

  Each asset is the upstream tarball byte for byte, with the browse CLI version in its name and in
  `package/package.json`. It has no schema or API version of its own: the artefact is a binary archive, and the CLI
  version is the one contract it carries. [Releases](releases.md) records the size and SHA-256 of every asset of every
  release. The docs site is published separately to GitHub Pages from `master`, not as a release artefact.

- **Consumes:** the four tarballs of [anomalyco/browse](https://github.com/anomalyco/browse), from Anomaly's release
  service, pinned by its upstream version, its size in bytes and its SHA-256.

  - While the channel names the version, the values come from its manifest at
    <https://anoma.ly/release/browse/cli/stable.json>.
  - Once the channel has moved on, they come from browse-plugin's
    [`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json).

  A tarball that fails either check is downloaded again, never repaired. A value is never guessed and never taken from
  another version. The values are recorded on [Releases](releases.md).

- **Run by:** people and builds that download an asset and pin it by tag, size and SHA-256. Nothing installs it
  automatically, and `deploy` does not pin it.

  The owner cuts each release by hand, as [Mirroring a release](../development/mirroring-a-release.md) describes.
  browse-plugin records the same bytes in its pin, and its releases carry the binary that pin names, so this mirror is
  a second source of the same bytes rather than the plugin's install path.

## Where the line is

The two repositories meet at the pin, not at a package: browse-plugin's `manifest/browse.json` records the same
version, size and SHA-256 as one row of [Releases](releases.md). No code in either repository reads the other's files:
the release table here and the pin there are written from the same upstream values, in the same window, because both
must name the same bytes.
