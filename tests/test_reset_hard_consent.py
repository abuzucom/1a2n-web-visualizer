#!/usr/bin/env python3
"""Tests for the Rule 2 consent route on `git reset --hard`.

AGENTS.md Rule 2 routes `git reset --hard` on a feature branch to active
human consent. An unattended session has no human to answer, so the ask
becomes a deny there. The branch gate refuses the command on a stable branch.
tests/test_primary_branch_read_only.py covers that refusal.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# A direct `unittest tests.<module>` run does not put this directory on the
# path. CI uses both discovery and direct runs.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_block_destructive_bash import (
    BLOCKING_EXIT_CODE,
    VALID_GATE_MODULES,
    create_scratch_repository,
    hook_worker,
    run_isolated_git,
)

RESET_COMMAND = "git reset --hard origin/main"
RESET_TARGET_REF = "refs/remotes/origin/main"
UNATTENDED_MODES = ("bypassPermissions", "dontAsk")


def run_reset_hook(repository: str, permission_mode: str = "default") -> tuple:
    """Return the hook's (exit code, decision) for the reset in `repository`."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "permission_mode": permission_mode,
        "cwd": repository,
        "tool_input": {"command": RESET_COMMAND},
    }
    code, stdout, _stderr = hook_worker().invoke(payload)
    decision = ""
    if stdout.strip():
        decision = json.loads(stdout)["hookSpecificOutput"]["permissionDecision"]
    return code, decision


class ResetHardConsentTest(unittest.TestCase):
    """The Bash gate asks for consent and never runs the reset silently."""

    def setUp(self):
        """Point origin/main at a commit with gate files that pass verification.

        The gate verifies the gate files at the reset target. The origin/main
        ref of the checkout can hold an older gate set that fails.
        """
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repository = create_scratch_repository(scratch.name, VALID_GATE_MODULES)
        run_isolated_git(Path(self.repository), ["update-ref", RESET_TARGET_REF, "HEAD~1"])

    def test_reset_hard_feature_branch_asks(self):
        """An attended session routes the reset to the human."""
        code, decision = run_reset_hook(self.repository)
        self.assertEqual(decision, "ask")
        self.assertNotEqual(code, BLOCKING_EXIT_CODE)

    def test_reset_hard_unattended_denies(self):
        """An unattended session has no human to consent, so the gate denies."""
        for mode in UNATTENDED_MODES:
            with self.subTest(mode=mode):
                code, decision = run_reset_hook(self.repository, mode)
                self.assertEqual(decision, "deny")
                self.assertEqual(code, BLOCKING_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()
