# Ticket 021: Add read-only DockURI catalog manifest and synthetic invocation tests for wellmanifest/lifecycle

- **ID**: ticket-021
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-29

## Goal and scope

Add `profiles/dockuri.json` (`wellmanifest.dockuri/manifest/v1`,
`catalog_only_no_execution_grant`, `grants_execution_authority: false`)
declaring 7 pure/read-only `wellmanifest/lifecycle` operations plus zero-skip
conformance and 7/7 live read-only invocation tests in
`tests/test_dockuri_manifest.py` (Atlas r6.52 P3 / Contract-Configuration).

## Acceptance criteria

- [x] AC-01: `profiles/dockuri.json` declares 7 unique closed pure/read-only operations with `grants_execution_authority: false`.
- [x] AC-02: `tests/test_dockuri_manifest.py` verifies strict JSON, secret-freedom, parameter parity, and invokes all 7/7 operations live.
- [x] AC-03: `ruff check`, full unittest suite, and `./project/governance-check.sh` pass cleanly.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
