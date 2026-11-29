# Mirroring a release

A mirror release copies one upstream browse release, without a rebuild: read the upstream values, download the four
tarballs, verify them, publish the tag and update this site. Only the owner cuts a tag and a release; an agent never
publishes one on its own.

```mermaid
flowchart LR
  A[Upstream channel manifest] --> B[Four tarballs]
  B --> C[Check size and SHA-256]
  C --> D[Tag v-version and release]
  D --> E[Release reference]
  D --> F[browse-plugin's pin]
```

## 1. Read the version and its values

Choose the upstream version to mirror, the one browse-plugin moves to, and read the channel manifest at
<https://anoma.ly/release/browse/cli/stable.json> while that version is the channel's current one. Record, for each
of the four targets, the path, the size and the SHA-256.

If the version has left the channel, its values are the ones browse-plugin's `manifest/browse.json` records for it.
Do not take a value from a different version or guess one.

## 2. Download the four tarballs

```bash
version=0.0.15
base=https://anoma.ly/release/browse/files
mkdir -p "browse-${version}" && cd "browse-${version}"

# One download for each target, from the path, size and SHA-256 the manifest gives:
curl -fsSLO "${base}/<hash>/opencode-browse-linux-x64-${version}.tgz"
```

## 3. Verify before renaming

```bash
file="opencode-browse-linux-x64-${version}.tgz"
sha=282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4
bytes=63212548

test "$(stat -c '%s' "$file")" = "$bytes"
printf '%s  %s\n' "$sha" "$file" | sha256sum -c -
```

Repeat for all four. A tarball that fails either check is downloaded again, not repaired.

## 4. Rename, never repack

```bash
mv "opencode-browse-linux-x64-${version}.tgz" "browse-linux-x64-gnu-${version}.tgz"
```

The four mirror names are on [Upstream](../reference/upstream.md). Unpack one and check the binary:

```bash
tar -xzf "browse-linux-x64-gnu-${version}.tgz"
./package/bin/browse --version
```

It must print the version. The archive's SHA-256 must still be the upstream value, since only the file name changed.

## 5. Update the docs

Edit [Releases](../reference/releases.md): the version heading and the four rows of the table. Open a pull request;
the `docs` job builds the site strictly and the `ci` check must pass.

## 6. Publish the release, as the owner

Create the release on a `main` commit whose CI passed, with the four tarballs:

```bash
version=0.0.15
gh release create "v${version}" browse-*-"${version}".tgz \
  --repo we-the-rebel-alliance/browse-binaries \
  --target main \
  --title "browse ${version} binaries" \
  --notes "Pinned browse ${version} tarballs for browse-plugin. The SHA-256 pins are in browse-plugin/manifest/browse.json."
```

Then read the published assets back and hash one again:

```bash
gh release view "v${version}" --repo we-the-rebel-alliance/browse-binaries --json assets
```

## 7. Move browse-plugin's pin

browse-plugin records the same tarballs in its own `manifest/browse.json`, at the upstream paths. Its pin moves in a
pull request there, so the plugin and the mirror name the same release in the same change window.
