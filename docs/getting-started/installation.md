# Installation

The tarballs are plain `.tgz` archives, one for each target. There is no installer and no package registry:
download the archive, check it against [the release reference](../reference/releases.md), and unpack it.

## Requirements

- macOS on arm64 or x64, or Linux on arm64 or x64 with glibc.
- `curl` and `tar`.
- `sha256sum` on Linux, or `shasum` on macOS.
- About 6 to 8 MB of disk for the unpacked Rust CLI binary (`v0.3.1`), beside the archive (earlier `v0.0.15` builds needed about 115 to 135 MB).

## Choose the asset

| Target | Asset | Upstream target |
|---|---|---|
| macOS arm64 | `browse-darwin-arm64-<version>.tgz` | `macos-arm64` |
| macOS x64 | `browse-darwin-x64-<version>.tgz` | `macos-x64` |
| Linux arm64 | `browse-linux-arm64-gnu-<version>.tgz` | `linux-arm64` |
| Linux x64 | `browse-linux-x64-gnu-<version>.tgz` | `linux-x64` |

## Download and unpack

```bash
version=0.3.1
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"

curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/v${version}/${name}"
printf '%s  %s\n' "b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925" "$name" | sha256sum -c -
tar -xzf "$name"
```

The archive holds three files: `package/bin/browse`, `package/LICENSE` and `package/package.json`. Move the binary
where you keep executables:

```bash
sudo install -m 0755 package/bin/browse /usr/local/bin/browse
browse --version
```

## Next

- [Quick start](quickstart.md) runs the first commands.
- [Verify a download](../guides/verify-a-download.md) checks the archive in more detail.
