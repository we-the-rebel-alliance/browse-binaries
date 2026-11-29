# Pin a tarball

A pin names one release, one asset, its size and its SHA-256, and checks all four on every download. It never follows
a channel, so a new upstream release cannot change what a build runs.

## The four values

| Value | Example | Where it comes from |
|---|---|---|
| Tag | `v0.0.15` | The release tag on this repository. |
| Asset | `browse-linux-x64-gnu-0.0.15.tgz` | The release's asset list. |
| Size | `63212548` | [Releases](../reference/releases.md), in bytes. |
| SHA-256 | `282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4` | [Releases](../reference/releases.md). |

browse-plugin records the same four values, plus the unpacked binary's size and SHA-256, in its
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json):

```json
{
  "target": "linux-x64",
  "asset": "opencode-browse-linux-x64-0.0.15.tgz",
  "url": "https://anoma.ly/release/browse/files/282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4/opencode-browse-linux-x64-0.0.15.tgz",
  "tgzSha256": "282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4",
  "tgzBytes": 63212548,
  "sha256": "df67bf95d4a5d86d27762b12fd502a2e02861882a449bd52e6fe08d74da90227",
  "bytes": 134781104
}
```

`tgzSha256` and `tgzBytes` describe the archive; `sha256` and `bytes` describe `package/bin/browse` after unpacking.
The archive values match this mirror's asset byte for byte, so either URL satisfies the same pin.

## Check the download

```bash
version=0.0.15
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"
sha=282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4
bytes=63212548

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
