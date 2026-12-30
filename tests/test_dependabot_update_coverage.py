#!/usr/bin/env python3
"""Hold Dependabot version updates to every pinned manifest and to develop."""
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEPENDABOT_CONFIG = REPO_ROOT / ".github" / "dependabot.yml"
ROOT_DIRECTORY = "/"
STAGING_BRANCH = "develop"
# Each root manifest needs the Dependabot ecosystem that reads it.
MANIFEST_ECOSYSTEMS = {
    "package.json": "npm",
    "Dockerfile": "docker",
    "requirements-checkers.txt": "pip",
    "requirements-ruff.txt": "pip",
}


def read_update_entries():
    """Return the updates list from the Dependabot configuration."""
    config = yaml.safe_load(DEPENDABOT_CONFIG.read_text(encoding="utf-8"))
    return config["updates"]


class DependabotUpdateCoverageTest(unittest.TestCase):
    """Every pinned manifest receives version updates through develop."""

    def test_root_manifests_have_update_entries(self):
        covered = {
            entry["package-ecosystem"] for entry in read_update_entries()
            if entry["directory"] == ROOT_DIRECTORY
        }
        for manifest, ecosystem in MANIFEST_ECOSYSTEMS.items():
            with self.subTest(manifest=manifest):
                self.assertTrue((REPO_ROOT / manifest).is_file())
                self.assertIn(ecosystem, covered)

    def test_every_entry_targets_develop(self):
        for entry in read_update_entries():
            with self.subTest(ecosystem=entry["package-ecosystem"]):
                self.assertEqual(entry.get("target-branch"), STAGING_BRANCH)


if __name__ == "__main__":
    unittest.main()
