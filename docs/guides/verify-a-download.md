# Verify a download

A release asset is checked by its size and its SHA-256, and the archive is checked by its contents. The values below
are for `browse-linux-x64-gnu-0.0.15.tgz`; [Releases](../reference/releases.md) has the values for every asset.

## 1. Compare the size

```bash
name=browse-linux-x64-gnu-0.0.15.tgz
stat -c '%s' "$name"
```

The value must be `63212548`. On macOS, `stat -f '%z' "$name"` prints the size.

## 2. Compare the SHA-256

On Linux:

```bash
printf '%s  %s\n' "282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4" "$name" | sha256sum -c -
```

On macOS:

```bash
printf '%s  %s\n' "282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4" "$name" | shasum -a 256 -c -
```

A match prints the file name and `OK`.

## 3. Look inside

```bash
tar tzf "$name"
```

The archive holds exactly three paths: `package/bin/browse`, `package/LICENSE` and `package/package.json`. Nothing
else is unpacked, and no install script runs.

## 4. Check the binary

```bash
tar -xzf "$name"
./package/bin/browse --version
```

The version must match the tag. The unpacked binary's size and SHA-256 are recorded in browse-plugin's
[`manifest/browse.json`](https://github.com/we-the-rebel-alliance/browse-plugin/blob/master/manifest/browse.json)
(`bytes` and `sha256` for each target), and they are the values the vendor publishes.

## If a check fails

Delete the file and download it again. If the second download fails the same check, do not run the binary: open an
[issue](https://github.com/we-the-rebel-alliance/browse-binaries/issues/new) with the tag, the asset name, the size
and the hash you saw.
