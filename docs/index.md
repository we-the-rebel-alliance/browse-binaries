---
hide:
  - navigation
  - toc
---

# browse-binaries

<p class="subtitle">The browse CLI, mirrored for browse-plugin's four targets.</p>

browse-binaries holds the browse CLI's released tarballs for macOS arm64 and x64, and Linux arm64 and x64 on glibc.
Each release carries the upstream tarball of that version byte for byte, under this repository's own tag, with the
size and SHA-256 of every asset written down.

The bytes are the ones browse-plugin pins in its `manifest/browse.json`, so a build that checks a size and a hash
gets the same binary from either source.

## Start here

<div class="grid cards" markdown>

-   **Install the CLI**

    ---

    Download the tarball for your target, verify it and run it.

    [:octicons-arrow-right-24: Installation](getting-started/installation.md)

-   **Check a download**

    ---

    Compare the size and SHA-256 with the reference, and look inside the archive.

    [:octicons-arrow-right-24: Verify a download](guides/verify-a-download.md)

-   **See what a release holds**

    ---

    Every asset of the current release, with its size, its SHA-256 and its upstream name.

    [:octicons-arrow-right-24: Releases](reference/releases.md)

-   **Mirror the next release**

    ---

    The owner's procedure, from the upstream manifest to the published tag.

    [:octicons-arrow-right-24: Mirroring a release](development/mirroring-a-release.md)

</div>

## What it is not

It is not a build of browse and it carries no source. The tarballs leave the vendor's release unchanged; this
repository keeps them where our own pins can reach them.
