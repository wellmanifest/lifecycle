# Ticket 013: Add version introspection flag to lifecycle CLI

- **ID**: ticket-013
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

Add standard `-V` / `--version` CLI version introspection to `lifecycle` in
`src/lifecycle.py` (linked to GitHub issue `wellmanifest/lifecycle#14`), clearing
Wellman `PYTHON-DIST-002` while keeping `src/lifecycle.py` standalone-copyable
and strictly `< 500` lines, and adding stdlib `unittest` coverage in
`tests/test_cli_version.py`.

## Acceptance criteria

- [x] AC-01: `lifecycle --version` and `-V` exit `0` and print
  `lifecycle <version>` resolved via `importlib.metadata.version` with fallback
  `"0.1.0.dev0"`, while keeping `src/lifecycle.py` strictly `< 500` lines.
- [x] AC-02: `PYTHONPATH=src:. python3 -m pytest -q -p no:cacheprovider`,
  `./project/governance-check.sh --base origin/main`, and `wellman check`
  (`PYTHON-DIST-002`) pass cleanly.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
