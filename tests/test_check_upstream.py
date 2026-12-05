"""Upstream version check and verified bump script: keeps the mirror's recorded releases current.

    python3 -m unittest discover -s tests -v
"""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


release = load("release", ROOT / "scripts" / "release.py")
check_upstream = load("check_upstream", ROOT / "scripts" / "check_upstream.py")


def blob(target, version):
    return f"browse {target} {version} tarball\n".encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def channel_manifest(version):
    targets = {}
    blobs = {}
    for target, upstream in release.TARGETS:
        data = blob(target, version)
        sha = digest(data)
        name = f"opencode-browse-{target}-{version}.tgz"
        url = f"https://anoma.ly/release/browse/files/{sha}/{name}"
        targets[upstream] = {
            "url": f"/release/browse/files/{sha}/{name}",
            "size": len(data),
            "sha256": sha,
        }
        blobs[url] = data
    return {"release": {"version": version, "targets": targets}}, blobs


def sample_docs(directory: Path):
    releases_md = directory / "releases.md"
    changelog_md = directory / "CHANGELOG.md"
    releases_md.write_text(
        "# Releases\n\nIntro.\n\n## v0.0.15\n\n| Target | Asset | Bytes | SHA-256 |\n|---|---|---:|---|\n",
        encoding="utf-8",
    )
    changelog_md.write_text(
        "# Changelog\n\nIntro.\n\n## 0.0.15 (2026-11-25)\n\n- Initial release.\n",
        encoding="utf-8",
    )
    return releases_md, changelog_md


class CheckUpstream(unittest.TestCase):
    def test_reports_outdated_when_channel_is_newer(self):
        manifest, _ = channel_manifest("0.3.1")
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, _ = sample_docs(Path(tmp))
            status = check_upstream.check_upstream(releases_path=releases_md, fetch=lambda _url: manifest)
            self.assertEqual("0.0.15", status.recorded)
            self.assertEqual("0.3.1", status.upstream)
            self.assertTrue(status.outdated)
            self.assertEqual(4, len(status.targets))

    def test_reports_up_to_date_when_channel_matches_newest(self):
        manifest, _ = channel_manifest("0.0.15")
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, _ = sample_docs(Path(tmp))
            status = check_upstream.check_upstream(releases_path=releases_md, fetch=lambda _url: manifest)
            self.assertFalse(status.outdated)
            self.assertEqual("0.0.15", status.to_dict()["upstream"])

    def test_refuses_manifest_with_no_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, _ = sample_docs(Path(tmp))
            with self.assertRaises(check_upstream.CheckError):
                check_upstream.check_upstream(releases_path=releases_md, fetch=lambda _url: {"release": {}})


class BumpRelease(unittest.TestCase):
    def _fetcher(self, blobs):
        def fetch(url, path):
            data = blobs[url]
            path.write_bytes(data)
            return len(data), digest(data)

        return fetch

    def test_bump_verifies_tarballs_and_prepends_newest_first_sections(self):
        manifest, blobs = channel_manifest("0.3.1")
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, changelog_md = sample_docs(Path(tmp))
            with redirect_stdout(io.StringIO()):
                version, _, _ = check_upstream.bump_release(
                    date_text="2026-12-05",
                    summary="Rust binary release.",
                    releases_path=releases_md,
                    changelog_path=changelog_md,
                    fetch_json=lambda _url: manifest,
                    fetch_file=self._fetcher(blobs),
                )
            self.assertEqual("0.3.1", version)
            releases_text = releases_md.read_text(encoding="utf-8")
            changelog_text = changelog_md.read_text(encoding="utf-8")
            self.assertEqual(["0.3.1", "0.0.15"], re.findall(r"(?m)^## v(\S+)$", releases_text))
            self.assertEqual(
                ["0.3.1", "0.0.15"],
                re.findall(r"(?m)^## (\d+\.\d+\.\d+) \(\d{4}-\d{2}-\d{2}\)$", changelog_text),
            )
            self.assertIn("browse-linux-x64-gnu-0.3.1.tgz", releases_text)
            self.assertIn("Rust binary release.", changelog_text)

    def test_dry_run_verifies_without_modifying_files(self):
        manifest, blobs = channel_manifest("0.3.1")
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, changelog_md = sample_docs(Path(tmp))
            before_releases = releases_md.read_text(encoding="utf-8")
            before_changelog = changelog_md.read_text(encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                version, release_section, changelog_section = check_upstream.bump_release(
                    date_text="2026-12-05",
                    dry_run=True,
                    releases_path=releases_md,
                    changelog_path=changelog_md,
                    fetch_json=lambda _url: manifest,
                    fetch_file=self._fetcher(blobs),
                )
            self.assertEqual("0.3.1", version)
            self.assertIn("## v0.3.1", release_section)
            self.assertIn("## 0.3.1 (2026-12-05)", changelog_section)
            self.assertEqual(before_releases, releases_md.read_text(encoding="utf-8"))
            self.assertEqual(before_changelog, changelog_md.read_text(encoding="utf-8"))

    def test_refuses_already_recorded_version(self):
        manifest, blobs = channel_manifest("0.0.15")
        with tempfile.TemporaryDirectory() as tmp:
            releases_md, changelog_md = sample_docs(Path(tmp))
            with self.assertRaises(check_upstream.CheckError) as error:
                check_upstream.bump_release(
                    version="0.0.15",
                    date_text="2026-12-05",
                    releases_path=releases_md,
                    changelog_path=changelog_md,
                    fetch_json=lambda _url: manifest,
                    fetch_file=self._fetcher(blobs),
                )
            self.assertIn("already recorded", str(error.exception))

    def test_refuses_tampered_download_without_writing_docs(self):
        manifest, _ = channel_manifest("0.3.1")

        def bad_fetch(_url, path):
            data = b"tampered"
            path.write_bytes(data)
            return len(data), digest(data)

        with tempfile.TemporaryDirectory() as tmp:
            releases_md, changelog_md = sample_docs(Path(tmp))
            before_releases = releases_md.read_text(encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(release.ReleaseError):
                    check_upstream.bump_release(
                        date_text="2026-12-05",
                        releases_path=releases_md,
                        changelog_path=changelog_md,
                        fetch_json=lambda _url: manifest,
                        fetch_file=bad_fetch,
                    )
            self.assertEqual(before_releases, releases_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
