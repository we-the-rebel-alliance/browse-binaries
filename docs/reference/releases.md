# Releases

Each release is a tag `v<version>` with one tarball for each target. The version is the upstream browse CLI version,
and the bytes are the upstream release's, unchanged.

## v0.0.15

| Target | Asset | Bytes | SHA-256 |
|---|---|---:|---|
| macOS arm64 | `browse-darwin-arm64-0.0.15.tgz` | 53044397 | `b0b3a7caa6e0dbc6a21ac689b95cc6aa47e024bf57e72b70d19aa376d8c1d0a7` |
| macOS x64 | `browse-darwin-x64-0.0.15.tgz` | 54688559 | `591f5d17578254ce1ce47b255afef4848d601958ca321ad31ca1a47f4dbc9689` |
| Linux arm64 | `browse-linux-arm64-gnu-0.0.15.tgz` | 63922965 | `8b631e3db22926f74be63967fa75e71b02a3d9c2cb3985b5dd1639ae5a5efd30` |
| Linux x64 | `browse-linux-x64-gnu-0.0.15.tgz` | 63212548 | `282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4` |

Every asset is the upstream tarball of the same version, byte for byte. Its upstream name and target are on
[Upstream](upstream.md); the unpacked binary's size and SHA-256 are in browse-plugin's
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json).

A release made by the `release` workflow also carries `SHA256SUMS`, one `<sha256>  <asset>` line for each of the four
tarballs. v0.0.15 carries the four tarballs alone.

Every release is listed on the
[releases page](https://github.com/we-the-rebel-alliance/browse-binaries/releases).

## Checking an asset

```bash
tag=v0.0.15
asset=browse-linux-x64-gnu-0.0.15.tgz
curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/${tag}/${asset}"
```

Compare the size with the table, then the SHA-256, as [Verify a download](../guides/verify-a-download.md) shows.
