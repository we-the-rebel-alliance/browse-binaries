# Upstream

The browse CLI is built and published by Anomaly, at
[anomalyco/browse](https://github.com/anomalyco/browse). Its release service publishes a channel manifest at
<https://anoma.ly/release/browse/cli/stable.json>, with one entry for each target:

| Field | Meaning |
|---|---|
| `release.version` | The CLI version, which becomes the mirror's tag `v<version>`. |
| `release.targets.<target>.url` | The tarball's path on the release service. |
| `release.targets.<target>.size` | The tarball's size in bytes. |
| `release.targets.<target>.sha256` | The tarball's SHA-256. |

The manifest describes the channel's current version, which is not necessarily the release mirrored here. For a
mirrored release, the values to check are the ones recorded in [Releases](releases.md) and in browse-plugin's
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json).

## Names

The mirror keeps the tarballs unchanged and renames only the files, after the target.

| Mirror target | Upstream target | Mirror asset | Upstream asset |
|---|---|---|---|
| `darwin-arm64` | `macos-arm64` | `browse-darwin-arm64-<version>.tgz` | `opencode-browse-darwin-arm64-<version>.tgz` |
| `darwin-x64` | `macos-x64` | `browse-darwin-x64-<version>.tgz` | `opencode-browse-darwin-x64-<version>.tgz` |
| `linux-arm64-gnu` | `linux-arm64` | `browse-linux-arm64-gnu-<version>.tgz` | `opencode-browse-linux-arm64-<version>.tgz` |
| `linux-x64-gnu` | `linux-x64` | `browse-linux-x64-gnu-<version>.tgz` | `opencode-browse-linux-x64-<version>.tgz` |

## Archive contents

Every upstream tarball, and so every mirror asset, holds the same three paths:

| Path | What it is |
|---|---|
| `package/bin/browse` | The CLI for the target. |
| `package/LICENSE` | The upstream MIT licence, copyright (c) 2025 opencode. |
| `package/package.json` | The upstream package metadata, including the version. |
