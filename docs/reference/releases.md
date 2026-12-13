# Releases

Each release is a tag `v<version>` with one tarball for each target. The version is the upstream browse CLI version,
and the bytes are the upstream release's, unchanged.

## v0.4.0

| Target | Asset | Bytes | SHA-256 |
|---|---|---:|---|
| macOS arm64 | `browse-darwin-arm64-0.4.0.tgz` | 3502544 | `71cc9be37583f0a628759bdc119f7534e10e010671b47449dfbe4ac00b14cd20` |
| macOS x64 | `browse-darwin-x64-0.4.0.tgz` | 3760222 | `ebb86f81b1064b0082ffa65a4606ddcf86b6e9e2e52a883ba2bb2dd235b98732` |
| Linux arm64 | `browse-linux-arm64-gnu-0.4.0.tgz` | 3910729 | `095652f9325b69011441b0d61b330462ba75ef48ca343742234636fddc386192` |
| Linux x64 | `browse-linux-x64-gnu-0.4.0.tgz` | 4110054 | `7f9b4266a85428114c9a405f7c53eab159f2c5930c816fbfdbbf5a8f9d521986` |

## v0.3.1

| Target | Asset | Bytes | SHA-256 |
|---|---|---:|---|
| macOS arm64 | `browse-darwin-arm64-0.3.1.tgz` | 3282992 | `f0c1fd235248db78f601cf52c1a9d49fdd59ac5f2a80c27a2c84b98e1df02ad8` |
| macOS x64 | `browse-darwin-x64-0.3.1.tgz` | 3495487 | `c3f094d29ff6494e91f4bfcefa358e912a71bb5ff7ca61ff204d6b8a75a992dd` |
| Linux arm64 | `browse-linux-arm64-gnu-0.3.1.tgz` | 3720410 | `f1dce55957f6a1856a768e261c0b32e133a29902e0281499468b646c1c6b9af5` |
| Linux x64 | `browse-linux-x64-gnu-0.3.1.tgz` | 3899226 | `b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925` |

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
tag=v0.4.0
asset=browse-linux-x64-gnu-0.4.0.tgz
curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/${tag}/${asset}"
```

Compare the size with the table, then the SHA-256, as [Verify a download](../guides/verify-a-download.md) shows.
