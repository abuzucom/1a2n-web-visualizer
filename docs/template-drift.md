# Template drift

This file records local differences from the `abuzucom/agents` template.
The template revision is `122dbc77eb2f087285ae5fbed471e8c2a13a8ca0` (v2.92.0).

## Taken

Everything that the sections below do not list. That includes the policy with
its copies, `scripts/`, `hooks/`, `skills/`, `tests/`, `broker/`,
`integrations/pi/`, the client settings, and five policy workflows.

## Declined

- `release.yml`, `scripts/release.py`, and
  `hooks/workflow-scripts.local.txt`. These files serve the source repository.
- `docs/agent-policy/source-orientation.md`, `docs/gate-threat-model.md`,
  `docs/review-read-check-coverage.md`, `docs/codeql-triage.md`,
  `policy-digests.json`, `DRIFT.md`, and `adopters/`.
- `LICENSE`, `SECURITY.md`, `CHANGELOG.md`, `README.md`, and the `.github`
  templates as copies. A license needs its own decision.
- The test modules that read a declined file: `test_release_*`,
  `test_policy_size_report_*`,
  `test_policy_marker_names`, and `test_source_publishing_scripts`.

## Current drift

- `checks.yml` sets a 180 second shard limit. `sync-check.yml` keeps the
  template limits.
- `Makefile`, `sync-check.yml`, and `scripts/check_agent_prose_gate.py` name
  the prose files of this repository.
- `.gitattributes`, `.claudeignore`, `.editorconfig`, and `.gitignore` hold
  the local entries after the template entries.
- `hook-coverage-baseline.json` is the template file. The tool refuses to
  write a baseline as root.
- The review callers pin `abuzucom/agents-personas` v1.19.1 at
  `e66cbfd223eecf1172cb9bcefe9e4f8038acb631`.
  The template pins 1.6.2.
- `.pre-commit-config.yaml` keeps the wider local file patterns of the
  hashing and secret checks.
- `quality-review-pr.yml` keeps `actions/github-script` v9.0.0. The template
  pins v7.1.0.
- `sync-check.yml` drops the AgentLint step of the template.
- `scripts/check_local_paths.py` classifies each distinct character once. It
  also skips the path pattern on text without a profile root. In ASCII text
  without a match it scans only the lines that need decoding.
  `shared-files.json` records the local digest. The preset data made the full
  scan pass the limit of `tests/test_complete_gate_adoption_main.py`.
  `tests/test_local_path_scan_speed.py` covers the change.
- `tests/test_reset_hard_consent.py` and
  `tests/test_gate_bypass_regressions.py` run their hard reset cases in a
  scratch repository. Older commits of this repository hold gate files that
  fail static verification.
- `copy_gate_root` in `tests/test_pi_broker_snapshot.py` leaves out the preset
  data. A copy with that data made the macOS job pass the 15 second limit of
  the gate transaction tests.

## Records from earlier updates

These records predate v2.92.0. Git history holds the full earlier file.
The release replaced every template file that these records call changed.

#### `docs/project-orientation.md` and `docs/repo-guide.md`

Expected to differ. `scripts/sync.py` caps the assembled policy at 64 KiB.
The template's `AGENTS.md` plus `docs/agent-policy/*.md` leave little room.
The orientation stub names only the paths that must never be
hand-edited and points to `docs/repo-guide.md`. The guide holds the full
commands, protected paths, architecture, and gotchas outside the injected
policy.

#### GitHub Actions pins

Expected to differ. Every action uses a full commit SHA with a release
comment. Two pin sets coexist:

- The adopted template workflows keep the template pins.
  `scripts/check_compliance_tree.py` trusts only the exact checkout and
  setup-python steps of `immutable-conflict-check.yml`. Template tests also
  assert the `github-script` pin in `gate-integrity.yml`.
- `checks.yml`, `protected-files.yml`, and `quality-review-pr.yml` keep this
  repository's pins.

`tests/test_action_version_pins.py` accepts both reviewed SHAs for
`actions/checkout`, `actions/setup-python`, and `actions/github-script`.
The template workflows drop the AgentLint step. AgentLint is an unapproved
third-party action.

#### Prose file lists

Expected to differ. `sync-check.yml`, the `Makefile` `PROSE_FILES` list, and
`TARGET_FILES` in `scripts/check_agent_prose_gate.py` name this repository's
prose files instead of the template's.

#### Repository configuration files

Expected to differ. `.pre-commit-config.yaml` extends the Python checks to
`tools/`. `.gitignore`, `.claudeignore`, `.editorconfig`, and
`.gitattributes` keep this repository's entries beside the template entries.

#### `checks.yml`

Expected to differ. This repository's own workflow runs the application
tests, preset validation, and HTML checks. Its four checker installs pin
Python 3.14 and install hashed wheels only, like the template workflows.
`tests/test_scan_and_hash_wiring.py` counts nine checker installs instead of
the template's five.

#### Persona review callers

Expected to differ. Every agents-personas caller pins 1.19.1 at `e66cbfd`.
The template pins 0.22.0 at `c43f459`. `abuzucom/agents#182` tracks the
template pin. The affected files:

- `security-review-pr.yml`, `quality-review-pr.yml`, and
  `persona-review-labels.yml`.
- `.compliance-tree-exemptions.json`. The manifest records the SHA-256 of
  the re-pinned `persona-review-labels.yml` and its reusable workflow pins.
- `tests/test_security_review_wiring.py`,
  `tests/test_quality_review_wiring.py`, and
  `tests/test_persona_label_review_wiring.py`.

`quality-review-pr.yml` keeps this repository's `actions/github-script`
pin. The quality wiring test reads each upstream workflow trigger from its
workflow file and checks that the run lookup uses that event.

#### `hooks/_gate_core.py`

True drift. The file keeps this repository's lexical UNC path classification
for infrastructure paths through `_is_unc_path`.
`tests/test_unc_infrastructure_paths.py` covers it. `shared-files.json`
records the local digest. Upstream review is pending.

#### Declined wiring assertions

Two template tests assert files that only the template repository ships.
This adoption removes those two methods under recorded active human
sign-off. The other methods in each file still run.
`abuzucom/agents#187` tracks the upstream fix.

- `tests/test_policy_marker_names.py`,
  `MarkerNameTest.test_live_policy_uses_new_markers`. The method reads
  `docs/agent-policy/source-orientation.md`.
- `tests/test_source_publishing_scripts.py`,
  `SourcePublishingScriptListTest.test_local_list_supplies_release`. The
  method expects `scripts/release.py` entries in
  `hooks/workflow-scripts.local.txt`.

#### Code scanning alerts in template files

Expected to differ. CodeQL reports nine alerts in template files copied
unchanged. Maintainers dismissed each alert in this repository's code
scanning:

- Six `py/clear-text-logging-sensitive-data` alerts in
  `hooks/enforce_branch_name.py`, `hooks/_gate_core.py`, and
  `scripts/check_compliance_tree.py` are false positives. The hook protocol
  returns each decision as JSON on stdout. Each reason passes through the
  gate sanitizer first.
- Two `py/clear-text-storage-sensitive-data` alerts in
  `tests/test_trusted_test_runners.py` and
  `tests/test_trusted_gh_api_read_gate.py` are false positives. The tests
  write fixture files without secrets to temporary directories.
- The `actions/untrusted-checkout/medium` alert on
  `immutable-conflict-check.yml` stays as template design. The job runs the
  checker from the base branch. It reads the pull request head as data only
  and keeps no credentials.

#### Checkers and tests this repository holds alone

`scripts/check_protected_files.py` has no template counterpart.
The template declined `check_protected_files.py`. The
server-side backstop for edits to `hooks/`, `.claude/`, `.codex/`, `.gemini/`,
`.agents/`, and `docs/agent-policy/` is this repository's own, through
[`protected-file-review.md`](protected-file-review.md).

### Changing a template file here

Record the change above. Open an issue in `abuzucom/agents` naming the file,
the change, and whether it belongs upstream. The template adoption steps
require that issue. No check enforces it.
