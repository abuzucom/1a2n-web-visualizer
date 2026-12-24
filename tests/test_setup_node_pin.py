#!/usr/bin/env python3
"""Hold every actions/setup-node step to the reviewed pin."""
import string
import unittest
from pathlib import Path

import yaml


WORKFLOW_ROOT = Path(__file__).resolve().parent.parent / ".github" / "workflows"
ACTION_PREFIX = "actions/setup-node@"
# The reviewed actions/setup-node pin. A bump must change both values together.
REVIEWED_PIN = ("8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce", "v7.2.0")
FULL_SHA_LENGTH = 40
LOWERCASE_HEX = frozenset(string.digits + "abcdef")


def list_workflow_paths() -> list:
    """Return every workflow file under either YAML extension."""
    paths = sorted(WORKFLOW_ROOT.glob("*.yml"))
    paths.extend(sorted(WORKFLOW_ROOT.glob("*.yaml")))
    return paths


def read_parsed_revisions(path: Path) -> list:
    """Return the setup-node revision of each step in one parsed workflow."""
    workflow = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    revisions = []
    for job in (workflow.get("jobs") or {}).values():
        for step in job.get("steps") or []:
            uses = step.get("uses", "")
            if uses.startswith(ACTION_PREFIX):
                revisions.append(uses[len(ACTION_PREFIX):])
    return revisions


def read_raw_comments(path: Path) -> list:
    """Return the trailing comment of each raw line that names setup-node."""
    comments = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if ACTION_PREFIX not in line:
            continue
        comments.append(line.rpartition("#")[2].strip())
    return comments


class SetupNodePinTest(unittest.TestCase):
    """Workflows run the reviewed setup-node commit under a matching comment."""

    def test_reviewed_revision_full_sha(self) -> None:
        revision = REVIEWED_PIN[0]
        self.assertEqual(len(revision), FULL_SHA_LENGTH)
        self.assertLessEqual(set(revision), LOWERCASE_HEX)

    def test_setup_node_steps_exist(self) -> None:
        found = [r for path in list_workflow_paths() for r in read_parsed_revisions(path)]
        self.assertTrue(found, "no actions/setup-node step found")

    def test_parsed_steps_match_raw(self) -> None:
        """A raw setup-node line that the YAML walk misses fails here."""
        for path in list_workflow_paths():
            with self.subTest(workflow=path.name):
                parsed = read_parsed_revisions(path)
                self.assertEqual(len(parsed), len(read_raw_comments(path)))

    def test_setup_node_revision_reviewed(self) -> None:
        for path in list_workflow_paths():
            for revision in read_parsed_revisions(path):
                with self.subTest(workflow=path.name):
                    self.assertEqual(revision, REVIEWED_PIN[0])

    def test_setup_node_comment_matches(self) -> None:
        for path in list_workflow_paths():
            for comment in read_raw_comments(path):
                with self.subTest(workflow=path.name):
                    self.assertEqual(comment, REVIEWED_PIN[1])


if __name__ == "__main__":
    unittest.main()
