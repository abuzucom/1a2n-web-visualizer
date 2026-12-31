#!/usr/bin/env python3
"""Hold the package manifest and lockfile to the newest changelog version."""
import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = REPO_ROOT / "CHANGELOG.md"
MANIFEST = REPO_ROOT / "package.json"
LOCKFILE = REPO_ROOT / "package-lock.json"
# npm records the root package under the empty key.
ROOT_PACKAGE_KEY = ""
VERSION_HEADING = re.compile(r"^## \[([^\]\s]+)\]", re.MULTILINE)
RECOVERY = "Set the newest CHANGELOG.md version in package.json and in both package-lock.json version fields."


def read_changelog_version() -> str:
    """Return the version in the first changelog version heading."""
    heading = VERSION_HEADING.search(CHANGELOG.read_text(encoding="utf-8"))
    if heading is None:
        raise ValueError("CHANGELOG.md has no version heading. Add one as ## [1.2.3] (YYYY-MM-DD).")
    return heading.group(1)


def read_json(path: Path) -> dict:
    """Return the parsed content of one JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


class PackageVersionSyncTest(unittest.TestCase):
    """Each package version field equals the newest changelog version."""

    def test_manifest_matches_changelog(self) -> None:
        self.assertEqual(read_json(MANIFEST)["version"], read_changelog_version(), RECOVERY)

    def test_lockfile_matches_changelog(self) -> None:
        lockfile = read_json(LOCKFILE)
        expected_version = read_changelog_version()
        self.assertEqual(lockfile["version"], expected_version, RECOVERY)
        self.assertEqual(lockfile["packages"][ROOT_PACKAGE_KEY]["version"], expected_version, RECOVERY)


if __name__ == "__main__":
    unittest.main()
