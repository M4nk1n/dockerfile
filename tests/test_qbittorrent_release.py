from pathlib import Path
import tempfile
import unittest

from scripts.ci import changed_projects, qbittorrent_base_version, release_tag
from scripts.qbittorrent_release import update_version


class QbittorrentReleaseTests(unittest.TestCase):
    def test_new_release_updates_version_and_base_image(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "version").write_text("5.2.3.10\n")
            release = dict(tag_name="release-5.2.4.10", draft=False, prerelease=False)
            self.assertEqual(update_version(release, directory), ("release-5.2.4.10", True))
            self.assertEqual((directory / "version").read_text(), "5.2.4.10\n")
            self.assertEqual(qbittorrent_base_version(directory), "5.2.4")
            self.assertEqual(update_version(release, directory), ("release-5.2.4.10", False))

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
                    update_version(release, directory)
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


if __name__ == "__main__":
    unittest.main()
