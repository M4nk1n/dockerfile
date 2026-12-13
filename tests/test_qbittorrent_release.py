import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from scripts.ci import changed_projects, qbittorrent_base_version, release_tag
from scripts.release import update_version

REPO = Path(__file__).resolve().parents[1]


class QbittorrentReleaseTests(unittest.TestCase):
    def test_new_release_updates_version_and_base_image(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "version").write_text("5.2.3.10\n")
            release = dict(tag_name="release-5.2.4.10", draft=False, prerelease=False)
            self.assertEqual(update_version("qbittorrent-enhanced", release, directory),
                             ("release-5.2.4.10", True))
            self.assertEqual((directory / "version").read_text(), "5.2.4.10\n")
            self.assertEqual(qbittorrent_base_version(directory), "5.2.4")
            self.assertEqual(update_version("qbittorrent-enhanced", release, directory),
                             ("release-5.2.4.10", False))

    def test_invalid_releases_do_not_change_version(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            version = directory / "version"
            version.write_text("5.2.3.10\n")
            cases = [dict(tag_name=tag, draft=False, prerelease=False) for tag in
                     ("", "5.2.4.10", "release-5.2.4", "release-5.2.4.10-beta",
                      "release-5.2.4.10\ninjected=true", "$(id)", None)]
            cases += [dict(tag_name="release-5.2.4.10", draft=True, prerelease=False),
                      dict(tag_name="release-5.2.4.10", draft=False, prerelease=True), {}]
            for release in cases:
                with self.subTest(release=release), self.assertRaises((ValueError, KeyError)):
                    update_version("qbittorrent-enhanced", release, directory)
                self.assertEqual(version.read_text(), "5.2.3.10\n")

    def test_invalid_versions_have_no_base_image(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for value in ("5.2.4", "5.2.4.10-beta", "", "5.2.x.10", "5.2.4.10\n\n"):
                (directory / "version").write_text(value)
                with self.subTest(value=value), self.assertRaises(ValueError):
                    qbittorrent_base_version(directory)

    def test_version_commit_selects_qbittorrent_for_existing_publisher(self):
        root = Path(__file__).resolve().parents[1]
        directory = root / "packages/qbittorrent-enhanced"
        self.assertEqual(changed_projects(root, ["packages/qbittorrent-enhanced/version"]),
                         ["qbittorrent-enhanced"])
        version = (directory / "version").read_text().strip()
        self.assertEqual(release_tag(directory, "a" * 40), version)
        self.assertEqual(qbittorrent_base_version(directory), version.rsplit(".", 1)[0])

    def test_qbittorrent_build_uses_matching_linuxserver_tag(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("run.sh", "build.sh", "buildx.sh", "publish.sh"):
                shutil.copy2(REPO / name, root / name)
            shutil.copytree(REPO / "scripts", root / "scripts")
            qbit = root / "packages/qbittorrent-enhanced"
            qbit.mkdir(parents=True)
            (qbit / "Dockerfile").write_text("ARG QBITTORRENT_BASE_VERSION\n")
            (qbit / "version").write_text("5.2.4.10\n")
            binary = root / "bin"
            binary.mkdir()
            docker = binary / "docker"
            docker.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$DOCKER_LOG"\n')
            docker.chmod(0o755)
            log = root / "docker.log"
            env = dict(os.environ, PATH=f"{binary}:{os.environ['PATH']}", DOCKER_LOG=str(log))
            result = subprocess.run(
                ["bash", str(root / "run.sh"), "-d", "qbittorrent-enhanced", "-a", "test",
                 "-b", "-p", "--platform", "linux/amd64,linux/arm64"],
                cwd="/tmp", env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--build-arg QBITTORRENT_BASE_VERSION=5.2.4", log.read_text().strip())


if __name__ == "__main__":
    unittest.main()
