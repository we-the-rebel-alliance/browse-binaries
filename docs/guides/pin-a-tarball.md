# Pin a tarball

A pin names one release, one asset, its size and its SHA-256, and checks all four on every download. It never follows
a channel, so a new upstream release cannot change what a build runs.

## The four values

| Value | Example | Where it comes from |
|---|---|---|
| Tag | `v0.4.0` | The release tag on this repository. |
| Asset | `browse-linux-x64-gnu-0.4.0.tgz` | The release's asset list. |
| Size | `4110054` | [Releases](../reference/releases.md), in bytes. |
| SHA-256 | `7f9b4266a85428114c9a405f7c53eab159f2c5930c816fbfdbbf5a8f9d521986` | [Releases](../reference/releases.md). |

browse-plugin records the same four values, plus the unpacked binary's size and SHA-256, in its
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json):

```json
{
  "target": "linux-x64",
  "asset": "opencode-browse-linux-x64-0.4.0.tgz",
  "url": "https://anoma.ly/release/browse/files/7f9b4266a85428114c9a405f7c53eab159f2c5930c816fbfdbbf5a8f9d521986/opencode-browse-linux-x64-0.4.0.tgz",
  "tgzSha256": "7f9b4266a85428114c9a405f7c53eab159f2c5930c816fbfdbbf5a8f9d521986",
  "tgzBytes": 4110054,
  "sha256": "999917561bed6c7e30a59d8a0eccd0c3e1f91812afe7f840909bc877ffd01a7b",
  "bytes": 8772400
}
```

`tgzSha256` and `tgzBytes` describe the archive; `sha256` and `bytes` describe `package/bin/browse` after unpacking.
The archive values match this mirror's asset byte for byte, so either URL satisfies the same pin.

## Check the download

```bash
version=0.4.0
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"
sha=7f9b4266a85428114c9a405f7c53eab159f2c5930c816fbfdbbf5a8f9d521986
bytes=4110054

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
