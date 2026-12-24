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
# Flow style keeps the trailing version comment on the same line as the step.
WORKFLOW_TEMPLATE = "jobs:\n  build:\n    steps: [\n      {{uses: {reference}\n      }}]\n"


def list_workflow_paths() -> list:
    """Return every workflow file under either YAML extension."""
    paths = sorted(WORKFLOW_ROOT.glob("*.yml"))
    paths.extend(sorted(WORKFLOW_ROOT.glob("*.yaml")))
    return paths


def extract_parsed_revisions(text: str) -> list:
    """Return the setup-node revision of each step in a parsed workflow."""
    workflow = yaml.safe_load(text) or {}
    revisions = []
    for job in (workflow.get("jobs") or {}).values():
        for step in job.get("steps") or []:
            uses = step.get("uses", "")
            if uses.startswith(ACTION_PREFIX):
                revisions.append(uses[len(ACTION_PREFIX):])
    return revisions


def extract_raw_pins(text: str) -> list:
    """Return the revision and trailing comment of each raw setup-node line."""
    pins = []
    for line in text.splitlines():
        _, marker, remainder = line.partition(ACTION_PREFIX)
        if not marker:
            continue
        reference, _, comment = remainder.partition("#")
        fields = reference.split()
        pins.append((fields[0] if fields else "", comment.strip()))
    return pins


def find_pin_problems(text: str) -> list:
    """Return one message for each way a workflow departs from the pin."""
    raw_pins = extract_raw_pins(text)
    problems = []
    # A raw line outside a parsed step, or a step the raw scan misses, differs here.
    if sorted(extract_parsed_revisions(text)) != sorted(pin[0] for pin in raw_pins):
        problems.append("raw setup-node lines differ from the parsed steps")
    for revision, comment in raw_pins:
        if revision != REVIEWED_PIN[0]:
            problems.append("revision %s is not the reviewed commit" % revision)
        if comment != REVIEWED_PIN[1]:
            problems.append("comment %r is not the reviewed version" % comment)
    return problems


class SetupNodePinTest(unittest.TestCase):
    """Workflows run the reviewed setup-node commit under a matching comment."""

    def test_reviewed_revision_full_sha(self) -> None:
        revision = REVIEWED_PIN[0]
        self.assertEqual(len(revision), FULL_SHA_LENGTH)
        self.assertLessEqual(set(revision), LOWERCASE_HEX)

    def test_setup_node_steps_exist(self) -> None:
        found = []
        for path in list_workflow_paths():
            found.extend(extract_parsed_revisions(path.read_text(encoding="utf-8")))
        self.assertTrue(found, "no actions/setup-node step found")

    def test_workflows_hold_reviewed_pin(self) -> None:
        for path in list_workflow_paths():
            with self.subTest(workflow=path.name):
                self.assertEqual(find_pin_problems(path.read_text(encoding="utf-8")), [])


class PinProblemDetectionTest(unittest.TestCase):
    """The detector rejects each way a workflow can leave the reviewed pin."""

    def test_reviewed_pin_passes(self) -> None:
        reference = "%s%s # %s" % (ACTION_PREFIX, REVIEWED_PIN[0], REVIEWED_PIN[1])
        self.assertEqual(find_pin_problems(WORKFLOW_TEMPLATE.format(reference=reference)), [])

    def test_wrong_revision_fails(self) -> None:
        reference = "%s%s # %s" % (ACTION_PREFIX, "a" * FULL_SHA_LENGTH, REVIEWED_PIN[1])
        self.assertTrue(find_pin_problems(WORKFLOW_TEMPLATE.format(reference=reference)))

    def test_tag_reference_fails(self) -> None:
        reference = "%s%s # %s" % (ACTION_PREFIX, REVIEWED_PIN[1], REVIEWED_PIN[1])
        self.assertTrue(find_pin_problems(WORKFLOW_TEMPLATE.format(reference=reference)))

    def test_mismatched_comment_fails(self) -> None:
        reference = "%s%s # v7.1.0" % (ACTION_PREFIX, REVIEWED_PIN[0])
        self.assertTrue(find_pin_problems(WORKFLOW_TEMPLATE.format(reference=reference)))

    def test_missing_comment_fails(self) -> None:
        reference = ACTION_PREFIX + REVIEWED_PIN[0]
        self.assertTrue(find_pin_problems(WORKFLOW_TEMPLATE.format(reference=reference)))

    def test_unparsed_raw_line_fails(self) -> None:
        """A setup-node line outside a parsed step cannot hide behind a count."""
        reference = "%s%s # %s" % (ACTION_PREFIX, REVIEWED_PIN[0], REVIEWED_PIN[1])
        text = WORKFLOW_TEMPLATE.format(reference=reference)
        text += "# uses: %s\n" % reference
        self.assertEqual(
            find_pin_problems(text), ["raw setup-node lines differ from the parsed steps"])


if __name__ == "__main__":
    unittest.main()
