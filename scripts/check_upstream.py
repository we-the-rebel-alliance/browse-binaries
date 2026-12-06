#!/usr/bin/env python3
"""Check the upstream browse channel against recorded releases, or record a new verified release.

    python3 scripts/check_upstream.py check [--json] [--fail-if-outdated]
    python3 scripts/check_upstream.py bump [--version 0.3.1] [--date 2026-12-05] [--dry-run]

`check` compares the newest version recorded in `docs/reference/releases.md` with the live upstream channel
manifest at `https://anoma.ly/release/browse/cli/stable.json`.

`bump` resolves the requested version (or the channel's current version), downloads and verifies all four
target tarballs by size and SHA-256 through `scripts/release.py`, and inserts the new release table into
`docs/reference/releases.md` and the matching section into `CHANGELOG.md`. With `--dry-run`, it prints the
generated sections and writes nothing.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import tempfile

# Allow running both as `python3 scripts/check_upstream.py` and imported via importlib.
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import release  # noqa: E402

ROOT = SCRIPTS_DIR.parent
RELEASES_DOC = ROOT / "docs" / "reference" / "releases.md"
CHANGELOG_DOC = ROOT / "CHANGELOG.md"

TARGET_LABELS: dict[str, str] = {
    "darwin-arm64": "macOS arm64",
    "darwin-x64": "macOS x64",
    "linux-arm64-gnu": "Linux arm64",
    "linux-x64-gnu": "Linux x64",
}

RELEASE_HEADING = re.compile(r"(?m)^## v(\S+)$")
CHANGELOG_HEADING = re.compile(r"(?m)^## (\d+\.\d+\.\d+) \(\d{4}-\d{2}-\d{2}\)$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CheckError(Exception):
    """The upstream check or bump could not complete safely."""


@dataclass(frozen=True)
class Status:
    recorded: str | None
    upstream: str
    outdated: bool
    targets: tuple[release.Asset, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "recorded": self.recorded,
            "upstream": self.upstream,
            "outdated": self.outdated,
            "targets": [
                {
                    "target": asset.target,
                    "upstream": asset.upstream,
                    "asset": asset.name(self.upstream),
                    "url": asset.url,
                    "size": asset.size,
                    "sha256": asset.sha256,
                }
                for asset in self.targets
            ],
        }


def recorded_versions(releases_path: Path = RELEASES_DOC) -> list[str]:
    """Every version recorded in docs/reference/releases.md, in document order (newest first)."""
    if not releases_path.is_file():
        raise CheckError(f"{releases_path} is missing")
    return RELEASE_HEADING.findall(releases_path.read_text(encoding="utf-8"))


def _version_tuple(version: str) -> tuple[int, ...]:
    core = version.split("-", 1)[0].split("+", 1)[0]
    try:
        return tuple(int(part) for part in core.split("."))
    except ValueError as error:
        raise CheckError(f"cannot compare version {version!r}") from error


def check_upstream(
    releases_path: Path = RELEASES_DOC,
    fetch=release._json,
) -> Status:
    """Compare the newest recorded release against the upstream stable channel."""
    recorded_list = recorded_versions(releases_path)
    recorded = recorded_list[0] if recorded_list else None
    manifest = fetch(release.CHANNEL_URL)
    named = manifest.get("release") if isinstance(manifest, dict) else None
    upstream_raw = named.get("version") if isinstance(named, dict) else None
    if not isinstance(upstream_raw, str) or not upstream_raw.strip():
        raise CheckError("the upstream channel manifest names no release version")
    upstream = release.version_of(upstream_raw)
    parsed = release.from_channel(manifest, upstream)
    if parsed is None:
        raise CheckError(f"the upstream channel manifest did not resolve targets for {upstream}")
    outdated = recorded is None or _version_tuple(upstream) > _version_tuple(recorded)
    return Status(recorded=recorded, upstream=upstream, outdated=outdated, targets=parsed.assets)


def render_release_section(version: str, assets: tuple[release.Asset, ...]) -> str:
    """Render one `## v<version>` Markdown table matching docs/reference/releases.md."""
    rows = [
        f"## v{version}",
        "",
        "| Target | Asset | Bytes | SHA-256 |",
        "|---|---|---:|---|",
    ]
    for asset in assets:
        label = TARGET_LABELS.get(asset.target, asset.target)
        rows.append(f"| {label} | `{asset.name(version)}` | {asset.size} | `{asset.sha256}` |")
    return "\n".join(rows) + "\n"


def render_changelog_section(version: str, date_text: str, summary: str | None = None) -> str:
    """Render one `## <version> (<date>)` section matching CHANGELOG.md."""
    if not ISO_DATE.fullmatch(date_text):
        raise CheckError(f"date must be YYYY-MM-DD, got {date_text!r}")
    note = (
        summary.strip()
        if summary and summary.strip()
        else (
            f"Mirrored browse {version}'s four tarballs, one for each of macOS arm64 and x64, and Linux arm64 "
            "and x64 on glibc, with the size and SHA-256 of each verified against the upstream release."
        )
    )
    return f"## {version} ({date_text})\n\n- {note}\n"


def insert_before_first_section(document: str, heading_pattern: re.Pattern[str], section: str) -> str:
    """Insert a rendered section immediately before the first matching `##` heading."""
    match = heading_pattern.search(document)
    if match is None:
        return document.rstrip() + "\n\n" + section
    return document[: match.start()] + section + "\n" + document[match.start() :]


def bump_release(
    version: str | None = None,
    date_text: str | None = None,
    summary: str | None = None,
    dry_run: bool = False,
    releases_path: Path = RELEASES_DOC,
    changelog_path: Path = CHANGELOG_DOC,
    fetch_json=release._json,
    fetch_file=release.fetch_to,
) -> tuple[str, str, str]:
    """Verify all four tarballs for `version` (default: upstream stable) and record them."""
    if not releases_path.is_file():
        raise CheckError(f"{releases_path} is missing")
    if not changelog_path.is_file():
        raise CheckError(f"{changelog_path} is missing")

    if version is None:
        status = check_upstream(releases_path=releases_path, fetch=fetch_json)
        target_version = status.upstream
    else:
        target_version = release.version_of(version)

    already = recorded_versions(releases_path)
    if target_version in already:
        raise CheckError(f"browse {target_version} is already recorded in {releases_path.name}")

    day = date_text or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not ISO_DATE.fullmatch(day):
        raise CheckError(f"date must be YYYY-MM-DD, got {day!r}")
    with tempfile.TemporaryDirectory(prefix="browse-binaries-bump-") as tmp:
        verified = release.prepare(
            target_version,
            Path(tmp),
            fetch_json=fetch_json,
            fetch=fetch_file,
        )

    release_section = render_release_section(verified.version, verified.assets)
    changelog_section = render_changelog_section(verified.version, day, summary=summary)

    if not dry_run:
        releases_text = releases_path.read_text(encoding="utf-8")
        changelog_text = changelog_path.read_text(encoding="utf-8")
        releases_path.write_text(
            insert_before_first_section(releases_text, RELEASE_HEADING, release_section),
            encoding="utf-8",
        )
        changelog_path.write_text(
            insert_before_first_section(changelog_text, CHANGELOG_HEADING, changelog_section),
            encoding="utf-8",
        )

    return verified.version, release_section, changelog_section


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the upstream browse channel against recorded releases, or record a verified bump."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    check_parser = commands.add_parser(
        "check", help="compare the newest recorded release with the upstream stable channel"
    )
    check_parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    check_parser.add_argument(
        "--fail-if-outdated",
        action="store_true",
        help="exit with code 2 when the upstream channel names a newer version",
    )

    bump_parser = commands.add_parser(
        "bump", help="download, verify and record a new upstream release in docs/reference/releases.md and CHANGELOG.md"
    )
    bump_parser.add_argument(
        "--version", default=None, help="upstream version to record (defaults to the channel's current version)"
    )
    bump_parser.add_argument(
        "--date", default=None, help="changelog date in YYYY-MM-DD format (defaults to today in UTC)"
    )
    bump_parser.add_argument("--summary", default=None, help="single-bullet summary for CHANGELOG.md")
    bump_parser.add_argument(
        "--dry-run", action="store_true", help="verify the tarballs and print the sections without editing files"
    )

    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "check":
            status = check_upstream()
            if arguments.json:
                print(json.dumps(status.to_dict(), indent=2))
            else:
                recorded = status.recorded or "none"
                state = "outdated" if status.outdated else "up to date"
                print(f"recorded: {recorded}  upstream: {status.upstream}  status: {state}")
                for asset in status.targets:
                    print(f"  {asset.target:<16} {asset.name(status.upstream):<38} {asset.size:>9}  {asset.sha256}")
            return 2 if (arguments.fail_if_outdated and status.outdated) else 0

        version, release_section, changelog_section = bump_release(
            version=arguments.version,
            date_text=arguments.date,
            summary=arguments.summary,
            dry_run=arguments.dry_run,
        )
        if arguments.dry_run:
            print(release_section)
            print(changelog_section)
        else:
            print(f"recorded browse {version} in docs/reference/releases.md and CHANGELOG.md")
        return 0
    except (CheckError, release.ReleaseError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
