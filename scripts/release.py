#!/usr/bin/env python3
"""Mirror one browse release, or publish the files a mirror run prepared.

    python3 scripts/release.py prepare --version 0.0.15 --output-dir dist
    python3 scripts/release.py publish --version 0.0.15 --assets dist \
        --repository we-the-rebel-alliance/browse-binaries --target <master commit>

`prepare` reads the version's values, downloads and checks the four tarballs, renames them after the target and
writes SHA256SUMS. `publish` creates the tag and the Release from a prepared directory, and never replaces one.
The `release` workflow runs the two, and it is the only path to a published version.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

CHANNEL_URL = "https://anoma.ly/release/browse/cli/stable.json"
SERVICE_URL = "https://anoma.ly"
PIN_URL = (
    "https://raw.githubusercontent.com/we-the-rebel-alliance/browse-plugin/master/manifest/browse.json"
)
USER_AGENT = "browse-binaries-release/1"

# The mirror's target, and the upstream target its tarball comes from. docs/reference/upstream.md holds the
# same table, and tests/test_release.py fails when the two disagree.
TARGETS = (
    ("darwin-arm64", "macos-arm64"),
    ("darwin-x64", "macos-x64"),
    ("linux-arm64-gnu", "linux-arm64"),
    ("linux-x64-gnu", "linux-x64"),
)

VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
# An upstream asset is one file name. It becomes the name the download is written under, so it holds no folder.
ASSET_NAME = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]*\.tgz$")


class ReleaseError(Exception):
    """A release cannot be prepared or published, and nothing was replaced."""


@dataclass(frozen=True)
class Asset:
    """One tarball: where it comes from, what it must be, and the name it takes here."""

    target: str
    upstream: str
    url: str
    size: int
    sha256: str
    upstream_name: str

    def name(self, version: str) -> str:
        return f"browse-{self.target}-{version}.tgz"


@dataclass(frozen=True)
class Release:
    version: str
    source: str
    assets: tuple[Asset, ...]


def version_of(text: str) -> str:
    """The upstream version, without a leading `v`."""
    version = text.strip()
    if version.startswith("v"):
        version = version[1:]
    if not VERSION.fullmatch(version):
        raise ReleaseError(f"{text!r} is not a browse version such as 0.0.15")
    return version


def _field(value: object, key: str, context: str) -> object:
    if not isinstance(value, dict) or key not in value:
        raise ReleaseError(f"{context} has no {key}")
    return value[key]


def _asset(
    target: str, upstream: str, url: str, size: object, sha256: object, upstream_name: str
) -> Asset:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ReleaseError(f"{target}: the tarball's URL is not https: {url}")
    if not upstream_name.endswith(".tgz"):
        raise ReleaseError(f"{target}: the upstream asset is not a .tgz: {upstream_name}")
    if not ASSET_NAME.fullmatch(upstream_name):
        raise ReleaseError(f"{target}: the upstream asset is not a plain file name: {upstream_name!r}")
    try:
        bytes_ = int(size)
    except (TypeError, ValueError):
        raise ReleaseError(f"{target}: the size is not a whole number: {size!r}") from None
    if bytes_ <= 0:
        raise ReleaseError(f"{target}: the size is not positive: {bytes_}")
    digest = str(sha256).lower()
    if not SHA256.fullmatch(digest):
        raise ReleaseError(f"{target}: the SHA-256 is not 64 hexadecimal characters: {sha256!r}")
    return Asset(target, upstream, url, bytes_, digest, upstream_name)


class _HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """A redirect leads to another https URL or it is refused: a download never leaves TLS on its way."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme != "https":
            raise urllib.error.URLError(f"refused a redirect that leaves https: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpsOnlyRedirects)


def _open(url: str):
    """Open one https URL. Any other scheme is refused, at the first request and at every redirect."""
    if urllib.parse.urlparse(url).scheme != "https":
        raise ReleaseError(f"refused a URL that is not https: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return _OPENER.open(request, timeout=60)


def _json(url: str) -> dict:
    with _open(url) as response:
        return json.load(response)


def from_channel(manifest: dict, version: str) -> Release | None:
    """The channel's values, while it names the version; otherwise nothing."""
    release = manifest.get("release") or {}
    if release.get("version") != version:
        return None
    targets = release.get("targets") or {}
    assets = []
    for target, upstream in TARGETS:
        value = _field(targets, upstream, f"the channel manifest's {version} release")
        url = urllib.parse.urljoin(SERVICE_URL + "/", str(_field(value, "url", f"the channel's {upstream}")))
        name = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]
        assets.append(
            _asset(
                target,
                upstream,
                url,
                _field(value, "size", f"the channel's {upstream}"),
                _field(value, "sha256", f"the channel's {upstream}"),
                name,
            )
        )
    return Release(version, "the upstream channel manifest", tuple(assets))


def from_pin(pin: dict, version: str) -> Release | None:
    """browse-plugin's values, once the channel has moved past the version; otherwise nothing."""
    if pin.get("version") != version:
        return None
    targets = pin.get("targets") or {}
    assets = []
    for target, upstream in TARGETS:
        context = f"browse-plugin's pin for {version}"
        value = _field(targets, target, context)
        declared = _field(value, "target", context)
        if declared != upstream:
            raise ReleaseError(f"{context} calls {target} {declared!r}, not {upstream!r}")
        assets.append(
            _asset(
                target,
                upstream,
                str(_field(value, "url", context)),
                _field(value, "tgzBytes", context),
                _field(value, "tgzSha256", context),
                str(_field(value, "asset", context)),
            )
        )
    return Release(version, "browse-plugin's pin", tuple(assets))


def resolve(version: str, fetch=_json) -> Release:
    """The version's four values: from the channel while it names it, else from browse-plugin's pin."""
    channel = fetch(CHANNEL_URL)
    release = from_channel(channel, version)
    if release:
        return release
    pin = fetch(PIN_URL)
    release = from_pin(pin, version)
    if release:
        return release
    channel_version = (channel.get("release") or {}).get("version", "an unknown version")
    pin_version = pin.get("version", "an unknown version")
    raise ReleaseError(
        f"browse {version} is not mirrored: the channel names {channel_version}, and browse-plugin pins "
        f"{pin_version}. A version's values come from that version alone."
    )


def fetch_to(url: str, path: Path) -> tuple[int, str]:
    """Download one URL to a file, and return its size and SHA-256 as it was written."""
    digest = hashlib.sha256()
    size = 0
    with _open(url) as response, path.open("wb") as file:
        while chunk := response.read(1 << 20):
            file.write(chunk)
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def download(asset: Asset, version: str, directory: Path, fetch=fetch_to) -> Path:
    """Download, check, and rename to the mirror's name. A tarball that fails is downloaded again, never repaired."""
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / asset.upstream_name
    for attempt in (1, 2):
        try:
            size, digest = fetch(asset.url, source)
        except OSError as error:
            source.unlink(missing_ok=True)
            if attempt == 2:
                raise ReleaseError(f"{asset.upstream}: the download failed: {error}") from error
            continue
        if size == asset.size and digest == asset.sha256:
            destination = directory / asset.name(version)
            os.replace(source, destination)
            return destination
        source.unlink(missing_ok=True)
        if attempt == 1:
            print(
                f"{asset.upstream}: the download did not match the upstream size or SHA-256; downloading again",
                file=sys.stderr,
            )
    raise ReleaseError(
        f"{asset.upstream}: expected {asset.size} bytes and SHA-256 {asset.sha256}, "
        f"got {size} bytes and SHA-256 {digest}"
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_sums(directory: Path, version: str) -> Path:
    """Write `SHA256SUMS`, one `<sha256>  <asset>` line for each of the four tarballs."""
    names = sorted(f"browse-{target}-{version}.tgz" for target, _ in TARGETS)
    lines = []
    for name in names:
        path = directory / name
        if not path.is_file():
            raise ReleaseError(f"{path} is missing from the prepared files")
        lines.append(f"{sha256_file(path)}  {name}")
    sums = directory / "SHA256SUMS"
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums


def prepare(version: str, directory: Path, fetch_json=_json, fetch=fetch_to) -> Release:
    """Download, check, rename and sum the four tarballs for one version. This is the dry run."""
    release = resolve(version, fetch=fetch_json)
    print(f"browse {release.version}, from {release.source}")
    for asset in release.assets:
        path = download(asset, release.version, directory, fetch=fetch)
        print(f"{asset.target:<16} {path.name:<38} {asset.size:>9}  {asset.sha256}")
    sums = write_sums(directory, release.version)
    print(f"wrote {sums} with the {len(release.assets)} assets")
    return release


def verify_prepared(directory: Path, version: str) -> list[Path]:
    """Check the four tarballs and SHA256SUMS before anything is published."""
    sums = directory / "SHA256SUMS"
    if not sums.is_file():
        raise ReleaseError(f"{sums} is missing from the prepared files")
    expected = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not SHA256.fullmatch(parts[0].lower()):
            raise ReleaseError(f"{sums} has a line that is not '<sha256>  <asset>': {line!r}")
        expected[parts[1].lstrip("*")] = parts[0].lower()
    names = {f"browse-{target}-{version}.tgz" for target, _ in TARGETS}
    if set(expected) != names:
        raise ReleaseError(f"{sums} names {sorted(expected)}; expected {sorted(names)}")
    for name, value in expected.items():
        path = directory / name
        if not path.is_file():
            raise ReleaseError(f"{path} is missing from the prepared files")
        actual = sha256_file(path)
        if actual != value:
            raise ReleaseError(f"{path} has SHA-256 {actual}, not the {value} in SHA256SUMS")
    return [directory / name for name in sorted(names)] + [sums]


def _absent(result: subprocess.CompletedProcess, what: str) -> bool:
    if result.returncode == 0:
        return False
    output = f"{result.stdout or ''}{result.stderr or ''}".lower()
    if "not found" in output or "404" in output:
        return True
    raise ReleaseError(f"cannot check {what}: {(result.stderr or result.stdout or '').strip()}")


def check_absent(run, repository: str, tag: str) -> None:
    """Refuse a version that already has a Release or a tag: neither is replaced or reused."""
    result = run(
        ["gh", "release", "view", tag, "--repo", repository, "--json", "tagName"],
        capture_output=True,
        text=True,
    )
    if not _absent(result, f"the release {tag}"):
        raise ReleaseError(f"the release {tag} already exists; this workflow never replaces an asset")
    result = run(
        ["gh", "api", f"repos/{repository}/git/ref/tags/{tag}"],
        capture_output=True,
        text=True,
    )
    if not _absent(result, f"the tag {tag}"):
        raise ReleaseError(
            f"the tag {tag} already exists; the workflow makes the tag with the Release, and never reuses one"
        )


def publish(
    version: str,
    directory: Path,
    repository: str,
    target: str,
    run=subprocess.run,
) -> str:
    """Create the tag and the Release from a prepared directory, and read the assets back."""
    if not repository:
        raise ReleaseError("no repository was given")
    if not target:
        raise ReleaseError("no target commit was given")
    files = verify_prepared(directory, version)
    tag = f"v{version}"
    check_absent(run, repository, tag)
    result = run(
        [
            "gh",
            "release",
            "create",
            tag,
            *(str(path) for path in files),
            "--repo",
            repository,
            "--target",
            target,
            "--title",
            f"browse {version} binaries",
            "--notes",
            f"Mirrored browse {version} tarballs for browse-plugin. Each asset's SHA-256 is in SHA256SUMS.",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ReleaseError(f"gh release create {tag} failed: {(result.stderr or result.stdout).strip()}")
    result = run(
        ["gh", "release", "view", tag, "--repo", repository, "--json", "assets,url"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ReleaseError(
            f"the release {tag} was created but cannot be read back: "
            f"{(result.stderr or result.stdout).strip()}"
        )
    try:
        data = json.loads(result.stdout)
        sizes = {asset["name"]: int(asset["size"]) for asset in data.get("assets", [])}
    except (KeyError, TypeError, ValueError) as error:
        raise ReleaseError(f"the release {tag} cannot be read back: {error}") from error
    expected = {path.name: path.stat().st_size for path in files}
    if sizes != expected:
        raise ReleaseError(f"the release {tag} holds {sorted(sizes)}; expected {sorted(expected)}")
    return str(data.get("url") or f"the release {tag}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mirror and publish one browse release.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_parser = commands.add_parser(
        "prepare", help="download, check and name the four tarballs, and write SHA256SUMS"
    )
    prepare_parser.add_argument("--version", required=True, help="the upstream browse version, without the v")
    prepare_parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    publish_parser = commands.add_parser(
        "publish", help="create the tag and the Release from a prepared directory"
    )
    publish_parser.add_argument("--version", required=True, help="the upstream browse version, without the v")
    publish_parser.add_argument("--assets", type=Path, default=Path("dist"))
    publish_parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    publish_parser.add_argument("--target", default=os.environ.get("GITHUB_SHA", ""))
    arguments = parser.parse_args(argv)
    try:
        version = version_of(arguments.version)
        if arguments.command == "prepare":
            prepare(version, arguments.output_dir)
        else:
            print(f"published {publish(version, arguments.assets, arguments.repository, arguments.target)}")
        return 0
    except ReleaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
