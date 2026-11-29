# Quick start

## Download, verify and run

```bash
version=0.0.15
target=linux-x64-gnu
name="browse-${target}-${version}.tgz"
curl -fsSLO "https://github.com/we-the-rebel-alliance/browse-binaries/releases/download/v${version}/${name}"
printf '%s  %s\n' "282f6e9e8395eb918e6cde5c27f8222fdc6b415b6097b5373c18d07a2f871fa4" "$name" | sha256sum -c -
tar -xzf "$name"
./package/bin/browse --version
```

`browse --version` prints the upstream version, `0.0.15`. `browse --help` lists the commands.

## What the archive holds

| Path | What it is |
|---|---|
| `package/bin/browse` | The CLI for this target. |
| `package/LICENSE` | The upstream MIT licence. |
| `package/package.json` | The upstream package metadata, including the version. |

## First use

The CLI serves browse-plugin. Its own setup command configures an agent, checks which browsers carry the extension
and pairs one:

```bash
./package/bin/browse install
```

`browse --help` lists the rest. For the plugin's own installation, see
[browse-plugin](https://github.com/we-the-rebel-alliance/browse-plugin).
