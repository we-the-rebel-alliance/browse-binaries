"""The release workflow, and the script it runs: one dispatch mirrors a version, and nothing replaces an asset.

The workflow publishes only from `master`, a dry run stops after the checks, and only the `publish` job holds a
write token. The script resolves a version's values from the channel while it names the version or from
browse-plugin's pin once it has moved on, checks each tarball's size and SHA-256, names it after the target,
writes `SHA256SUMS`, and creates the tag and the Release only when neither exists. Both jobs also check the prepared
files with `sha256sum -c SHA256SUMS`, so an asset is never uploaded or published that its own sums do not name.
Remove one of those and a test here fails.

    python3 -m unittest discover -s tests -v
"""

from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from subprocess import CompletedProcess
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def load():
    spec = importlib.util.spec_from_file_location("release", ROOT / "scripts" / "release.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


release = load()


def workflow(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def job(text, name):
    """One job's lines, from its `  name:` to the next key at that level."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines)
                 if re.fullmatch(rf"  {re.escape(name)}:\s*(#.*)?", line))
    block = []
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= 2 and not line.lstrip().startswith("#"):
            break
        block.append(line)
    return block


def own(block, key):
    """A job's own `key:` values, at four spaces: not a step's, and not a step input's."""
    values = [m.group(1) for line in block
              if (m := re.fullmatch(rf"    {key}:\s*(.*?)\s*", line))]
    return [re.sub(r"\s+#.*$", "", value) for value in values]


def blob(target):
    return f"browse {target} tarball\n".encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def channel_manifest(version):
    targets = {}
    for target, upstream in release.TARGETS:
        data = blob(target)
        sha = digest(data)
        name = f"opencode-browse-{target}-{version}.tgz"
        targets[upstream] = {
            "url": f"/release/browse/files/{sha}/{name}",
            "size": len(data),
            "sha256": sha,
        }
    return {"release": {"version": version, "targets": targets}}


def pin_manifest(version):
    targets = {}
    for target, upstream in release.TARGETS:
        data = blob(target)
        sha = digest(data)
        name = f"opencode-browse-{target}-{version}.tgz"
        targets[target] = {
            "target": upstream,
            "asset": name,
            "url": f"https://anoma.ly/release/browse/files/{sha}/{name}",
            "tgzSha256": sha,
            "tgzBytes": len(data),
        }
    return {"version": version, "targets": targets}


def prepared(directory, version="0.0.15"):
    for target, _ in release.TARGETS:
        (directory / f"browse-{target}-{version}.tgz").write_bytes(blob(target))
    release.write_sums(directory, version)


class FakeGh:
    """The `gh` calls publish makes, with the release and tag present or absent."""

    def __init__(self, release_exists=False, tag_exists=False):
        self.release_exists = release_exists
        self.tag_exists = tag_exists
        self.created = None
        self.calls = []

    def __call__(self, argv, capture_output=True, text=True):
        self.calls.append(list(argv))
        command = argv[1:]
        if command[:2] == ["release", "view"]:
            if "assets,url" in command and self.created:
                files = [Path(arg) for arg in self.created
                         if arg.endswith((".tgz", "SHA256SUMS"))]
                assets = [{"name": path.name, "size": path.stat().st_size} for path in files]
                data = {
                    "url": "https://github.com/owner/repo/releases/v0.0.15",
                    "assets": assets,
                }
                return CompletedProcess(argv, 0, json.dumps(data), "")
            if self.release_exists:
                return CompletedProcess(argv, 0, "{}", "")
            return CompletedProcess(argv, 1, "", "release not found")
        if command[:1] == ["api"]:
            if self.tag_exists:
                return CompletedProcess(argv, 0, "{}", "")
            return CompletedProcess(argv, 1, "", "gh: Not Found (HTTP 404)")
        if command[:2] == ["release", "create"]:
            self.created = list(argv)
            return CompletedProcess(argv, 0, "", "")
        raise AssertionError(f"unexpected command: {argv}")


class ReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = workflow("release.yml")

    def test_the_dispatch_takes_the_version_and_an_optional_dry_run(self):
        dispatch = re.search(r"(?ms)^on:\n  workflow_dispatch:\n(.*?)(?=^\S)", self.text)
        self.assertIsNotNone(dispatch)
        body = dispatch.group(1)
        self.assertIn("      version:\n        description:", body)
        self.assertIn("        required: true", body)
        self.assertIn("      dry_run:\n        description:", body)
        self.assertIn("        default: false", body)

    def test_the_publish_job_runs_only_from_master_without_a_dry_run(self):
        self.assertEqual(
            ["inputs.dry_run == false && github.ref == 'refs/heads/master'"],
            own(job(self.text, "publish"), "if"),
        )

    def test_a_real_run_off_master_is_refused(self):
        block = "\n".join(job(self.text, "mirror"))
        self.assertRegex(block, r"(?m)^        if: inputs\.dry_run == false$")
        self.assertIn('if [ "$REF" != "refs/heads/master" ]; then', block)
        self.assertIn("nothing was published", block)

    def test_the_write_token_is_on_the_publish_job_alone(self):
        mirror = "\n".join(job(self.text, "mirror"))
        publish = "\n".join(job(self.text, "publish"))
        self.assertRegex(self.text, r"(?m)^permissions: \{\}$")
        self.assertIn("    permissions:\n      contents: read", mirror)
        self.assertIn("    permissions:\n      contents: write", publish)
        self.assertNotIn("contents: write", mirror)
        self.assertNotIn("contents: read", publish)

    def test_both_jobs_run_on_the_public_runner(self):
        for name in ("mirror", "publish"):
            with self.subTest(job=name):
                self.assertEqual(["boxd-public"], own(job(self.text, name), "runs-on"))

    def test_the_release_never_runs_on_a_pull_request(self):
        triggers = self.text.split("\njobs:\n", 1)[0]
        self.assertNotIn("pull_request", triggers)
        self.assertNotIn("push:", triggers)

    def test_every_action_is_pinned_by_commit(self):
        uses = re.findall(r"(?m)^\s+- uses:\s*(\S+)", self.text)
        self.assertTrue(uses)
        for action in uses:
            with self.subTest(action=action):
                self.assertRegex(action, r"@[0-9a-f]{40}$")

    def test_the_workflow_runs_the_script_and_never_clobbers(self):
        self.assertIn('python3 scripts/release.py prepare --version "$VERSION"', self.text)
        self.assertIn("python3 scripts/release.py publish", self.text)
        self.assertNotIn("--clobber", self.text)
        self.assertNotIn("--clobber", (ROOT / "scripts" / "release.py").read_text(encoding="utf-8"))

    def test_both_jobs_verify_the_prepared_files_with_sha256sum(self):
        # The prepared directory is only what publishes once `sha256sum -c SHA256SUMS` has checked every line: in
        # `mirror` before the files are uploaded, and in `publish` before the tag and the Release are made.
        for name in ("mirror", "publish"):
            with self.subTest(job=name):
                self.assertIn('(cd "$RUNNER_TEMP/release" && sha256sum -c SHA256SUMS)',
                              "\n".join(job(self.text, name)))

    def test_the_verification_step_comes_before_the_upload_and_the_release(self):
        for name, following in (("mirror", "upload-artifact"), ("publish", "release.py publish")):
            with self.subTest(job=name):
                steps = "\n".join(job(self.text, name))
                self.assertIn("sha256sum -c SHA256SUMS", steps)
                self.assertLess(steps.index("sha256sum -c SHA256SUMS"), steps.index(following),
                                f"{name} must verify SHA256SUMS before {following}")


class Targets(unittest.TestCase):
    def test_the_targets_are_the_ones_the_document_records(self):
        text = (ROOT / "docs" / "reference" / "upstream.md").read_text(encoding="utf-8")
        rows = re.findall(r"(?m)^\| `([\w-]+)` \| `([\w-]+)` \| `([^`]+)` \| `([^`]+)` \|$", text)
        self.assertEqual(4, len(rows))
        self.assertEqual(list(release.TARGETS),
                         [(mirror, upstream) for mirror, upstream, _, _ in rows])
        for mirror, _, mirror_asset, upstream_asset in rows:
            with self.subTest(target=mirror):
                self.assertEqual(f"browse-{mirror}-<version>.tgz", mirror_asset)
                self.assertTrue(upstream_asset.startswith("opencode-browse-"))
                self.assertTrue(upstream_asset.endswith("-<version>.tgz"))


class Version(unittest.TestCase):
    def test_a_leading_v_is_accepted_and_dropped(self):
        self.assertEqual("0.0.15", release.version_of("v0.0.15"))

    def test_a_path_is_refused(self):
        for bad in ("../0.0.15", "0.0.15/x", ""):
            with self.subTest(version=bad), self.assertRaises(release.ReleaseError):
                release.version_of(bad)


class Sources(unittest.TestCase):
    """What a version's values may name: one file, and https the whole way."""

    def test_an_upstream_asset_that_names_a_folder_is_refused(self):
        for name in ("../../outside.tgz", "/tmp/outside.tgz", "folder/inside.tgz", "..tgz", ".hidden.tgz",
                     "a\\b.tgz", "opencode browse.tgz", ""):
            pin = pin_manifest("0.0.15")
            pin["targets"]["linux-x64-gnu"]["asset"] = name
            with self.subTest(asset=name), self.assertRaises(release.ReleaseError):
                release.from_pin(pin, "0.0.15")

    def test_a_refused_asset_name_writes_nothing(self):
        channel = channel_manifest("9.9.9")
        pin = pin_manifest("0.0.15")
        pin["targets"]["linux-x64-gnu"]["asset"] = "../escaped.tgz"
        fetched = []
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "release"
            with redirect_stdout(io.StringIO()), self.assertRaises(release.ReleaseError):
                release.prepare(
                    "0.0.15",
                    directory,
                    fetch_json=lambda url: channel if url == release.CHANNEL_URL else pin,
                    fetch=lambda url, path: fetched.append(url),
                )
            self.assertEqual([], fetched)
            self.assertEqual([], [path.name for path in Path(tmp).iterdir()])

    def test_the_upstream_names_in_use_are_plain_file_names(self):
        for version in ("0.0.15", "0.3.1", "1.0.0-rc.1"):
            for asset in release.from_pin(pin_manifest(version), version).assets:
                self.assertRegex(asset.upstream_name, release.ASSET_NAME)

    def test_a_tarball_url_that_is_not_https_is_refused(self):
        for url in ("http://anoma.ly/x.tgz", "file:///etc/x.tgz", "ftp://anoma.ly/x.tgz"):
            pin = pin_manifest("0.0.15")
            pin["targets"]["linux-x64-gnu"]["url"] = url
            with self.subTest(url=url), self.assertRaises(release.ReleaseError):
                release.from_pin(pin, "0.0.15")

    def test_only_an_https_url_is_opened(self):
        for url in ("http://anoma.ly/release/browse/cli/stable.json", "file:///etc/passwd", "ftp://anoma.ly/x",
                    "/etc/passwd", ""):
            with self.subTest(url=url), self.assertRaises(release.ReleaseError):
                release._open(url)

    def test_a_redirect_that_leaves_https_is_refused(self):
        handler = release._HttpsOnlyRedirects()
        request = release.urllib.request.Request(release.CHANNEL_URL)
        for location in ("http://anoma.ly/release/browse/cli/stable.json", "ftp://anoma.ly/stable.json"):
            with self.subTest(location=location), self.assertRaises(release.urllib.error.URLError):
                handler.redirect_request(request, None, 302, "Found", {}, location)
        followed = handler.redirect_request(request, None, 302, "Found", {}, "https://cdn.anoma.ly/stable.json")
        self.assertEqual("https://cdn.anoma.ly/stable.json", followed.full_url)

    def test_the_opener_follows_redirects_with_that_handler_alone(self):
        redirects = [handler for handler in release._OPENER.handlers
                     if isinstance(handler, release.urllib.request.HTTPRedirectHandler)]
        self.assertEqual([release._HttpsOnlyRedirects], [type(handler) for handler in redirects])

    def test_a_refused_redirect_is_a_failed_download_and_never_a_crash(self):
        # The refusal is an OSError, which `download` retries once and then reports.
        self.assertTrue(issubclass(release.urllib.error.URLError, OSError))


class Resolve(unittest.TestCase):
    def test_the_channel_is_used_while_it_names_the_version(self):
        channel = channel_manifest("9.9.9")
        pin = pin_manifest("0.0.15")
        got = release.resolve("9.9.9", fetch=lambda url: channel if url == release.CHANNEL_URL else pin)
        self.assertEqual("the upstream channel manifest", got.source)
        self.assertEqual([target for target, _ in release.TARGETS],
                         [asset.target for asset in got.assets])
        for asset in got.assets:
            self.assertTrue(asset.url.startswith("https://anoma.ly/release/browse/files/"))

    def test_the_pin_is_used_once_the_channel_has_moved_on(self):
        channel = channel_manifest("9.9.9")
        pin = pin_manifest("0.0.15")
        got = release.resolve("0.0.15", fetch=lambda url: channel if url == release.CHANNEL_URL else pin)
        self.assertEqual("browse-plugin's pin", got.source)
        self.assertEqual(
            {f"browse-{target}-0.0.15.tgz" for target, _ in release.TARGETS},
            {asset.name("0.0.15") for asset in got.assets},
        )

    def test_a_version_in_neither_source_is_refused(self):
        channel = channel_manifest("9.9.9")
        pin = pin_manifest("0.0.15")
        with self.assertRaises(release.ReleaseError) as error:
            release.resolve("1.2.3", fetch=lambda url: channel if url == release.CHANNEL_URL else pin)
        self.assertIn("the channel names 9.9.9", str(error.exception))
        self.assertIn("browse-plugin pins 0.0.15", str(error.exception))


class Prepare(unittest.TestCase):
    def sources(self, version="0.0.15"):
        channel = channel_manifest("9.9.9")
        pin = pin_manifest(version)
        return pin, {
            pin["targets"][target]["url"]: blob(target) for target, _ in release.TARGETS
        }, (lambda url: channel if url == release.CHANNEL_URL else pin)

    def fetch(self, blobs, calls=None, fail_first=False):
        def fetch(url, path):
            if calls is not None:
                calls.append(url)
            data = blobs[url]
            if fail_first and calls is not None and len(calls) == 1:
                data = b"not the tarball"
            path.write_bytes(data)
            return len(data), digest(data)
        return fetch

    def test_it_downloads_checks_renames_and_writes_the_sums(self):
        pin, blobs, fetch_json = self.sources()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with redirect_stdout(io.StringIO()) as output:
                got = release.prepare("0.0.15", directory,
                                      fetch_json=fetch_json, fetch=self.fetch(blobs))
            self.assertEqual([target for target, _ in release.TARGETS],
                             [asset.target for asset in got.assets])
            self.assertIn("from browse-plugin's pin", output.getvalue())
            self.assertEqual(
                {f"browse-{target}-0.0.15.tgz" for target, _ in release.TARGETS} | {"SHA256SUMS"},
                {path.name for path in directory.iterdir()},
            )
            lines = (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            self.assertEqual(4, len(lines))
            for line in lines:
                value, name = line.split("  ")
                with self.subTest(asset=name):
                    self.assertEqual(digest((directory / name).read_bytes()), value)

    def test_a_tarball_that_fails_its_check_is_downloaded_again(self):
        _, blobs, fetch_json = self.sources()
        calls = []
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                release.prepare("0.0.15", directory, fetch_json=fetch_json,
                                fetch=self.fetch(blobs, calls=calls, fail_first=True))
            self.assertEqual(5, len(calls))
            self.assertEqual(calls[0], calls[1])
            self.assertEqual(4, len(list(directory.glob("*.tgz"))))

    def test_a_tarball_that_fails_twice_is_refused(self):
        _, blobs, fetch_json = self.sources()

        def fetch(url, path):
            path.write_bytes(b"not the tarball")
            return len(b"not the tarball"), digest(b"not the tarball")

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(release.ReleaseError) as error:
                    release.prepare("0.0.15", directory, fetch_json=fetch_json, fetch=fetch)
            self.assertIn("expected", str(error.exception))
            self.assertEqual(0, len(list(directory.glob("*.tgz"))))

    def test_a_tarball_of_the_right_size_with_the_wrong_sha256_is_refused(self):
        version = "0.0.15"
        pin, blobs, fetch_json = self.sources(version)
        first, _ = release.TARGETS[0]
        expected = pin["targets"][first]["tgzSha256"]

        def fetch(url, path):
            data = b"x" * len(blobs[url])
            path.write_bytes(data)
            return len(data), digest(data)

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(release.ReleaseError) as error:
                    release.prepare(version, directory, fetch_json=fetch_json, fetch=fetch)
            message = str(error.exception)
            self.assertIn(expected, message)
            self.assertEqual(0, len(list(directory.glob("*.tgz"))))


class Publish(unittest.TestCase):
    def test_an_existing_release_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared(Path(tmp))
            gh = FakeGh(release_exists=True)
            with self.assertRaises(release.ReleaseError) as error:
                release.publish("0.0.15", Path(tmp), "owner/repo", "a" * 40, run=gh)
            self.assertIn("already exists", str(error.exception))
            self.assertIsNone(gh.created)

    def test_an_existing_tag_is_never_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared(Path(tmp))
            gh = FakeGh(tag_exists=True)
            with self.assertRaises(release.ReleaseError) as error:
                release.publish("0.0.15", Path(tmp), "owner/repo", "a" * 40, run=gh)
            self.assertIn("already exists", str(error.exception))
            self.assertIsNone(gh.created)

    def test_a_file_that_does_not_match_its_sum_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared(Path(tmp))
            (Path(tmp) / "browse-linux-x64-gnu-0.0.15.tgz").write_bytes(b"tampered")
            gh = FakeGh()
            with self.assertRaises(release.ReleaseError) as error:
                release.publish("0.0.15", Path(tmp), "owner/repo", "a" * 40, run=gh)
            self.assertIn("SHA256SUMS", str(error.exception))
            self.assertIsNone(gh.created)

    def test_it_creates_the_tag_and_the_release_from_the_prepared_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            prepared(Path(tmp))
            gh = FakeGh()
            url = release.publish("0.0.15", Path(tmp), "owner/repo", "a" * 40, run=gh)
            self.assertEqual(["gh", "release", "create", "v0.0.15"], gh.created[:4])
            self.assertIn("--target", gh.created)
            self.assertEqual("a" * 40, gh.created[gh.created.index("--target") + 1])
            self.assertNotIn("--clobber", gh.created)
            names = {Path(argument).name for argument in gh.created
                     if argument.endswith((".tgz", "SHA256SUMS"))}
            self.assertEqual(5, len(names))
            self.assertEqual("https://github.com/owner/repo/releases/v0.0.15", url)


if __name__ == "__main__":
    unittest.main()
