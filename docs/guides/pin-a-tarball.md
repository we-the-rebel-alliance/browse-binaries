# Pin a tarball

A pin names one release, one asset, its size and its SHA-256, and checks all four on every download. It never follows
a channel, so a new upstream release cannot change what a build runs.

## The four values

| Value | Example | Where it comes from |
|---|---|---|
| Tag | `v0.3.1` | The release tag on this repository. |
| Asset | `browse-linux-x64-gnu-0.3.1.tgz` | The release's asset list. |
| Size | `3899226` | [Releases](../reference/releases.md), in bytes. |
| SHA-256 | `b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925` | [Releases](../reference/releases.md). |

browse-plugin records the same four values, plus the unpacked binary's size and SHA-256, in its
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json):

```json
{
  "target": "linux-x64",
  "asset": "opencode-browse-linux-x64-0.3.1.tgz",
  "url": "https://anoma.ly/release/browse/files/b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925/opencode-browse-linux-x64-0.3.1.tgz",
  "tgzSha256": "b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925",
  "tgzBytes": 3899226,
  "sha256": "7298d7d6f5d4ea7247150f3f9b6289343cb31838ae9d0f53fd7375a1a39039d9",
  "bytes": 8313400
}
```

`tgzSha256` and `tgzBytes` describe the archive; `sha256` and `bytes` describe `package/bin/browse` after unpacking.
The archive values match this mirror's asset byte for byte, so either URL satisfies the same pin.

## Check the download

```bash
version=0.3.1
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"
sha=b3f6957a7b3a8d3cb2e7c0629f9a34a965c79aa0d31ef4f98fcec7077c2d1925
bytes=3899226

curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/v${version}/${name}"
test "$(stat -c '%s' "$name")" = "$bytes"
printf '%s  %s\n' "$sha" "$name" | sha256sum -c -
```

## Rules for a pin

- **Pin the tag, not `latest`.** A channel moves; a tag does not.
- **Record the values once**, when the version is chosen, and check downloads against that record, not against a
  value fetched from the same place at download time.
- **Check the unpacked binary too** if the build embeds it: the `sha256` and `bytes` fields cover `package/bin/browse`.
- **Move the pin in its own change.** A new version is a new tag, a new set of values and a review.
