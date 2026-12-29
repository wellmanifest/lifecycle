# Ticket 022: Disambiguate Lifecycle compaction audit DockURI ID

- **ID**: ticket-022
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` (Atlas r6.54 Lane C `kontynuuj`)

## Goal and scope

Resolve the bare logical-name collision on `audit_compaction` between
`wellmanifest/lifecycle` and `wellmanifest/policy-dsl` at the source DockURI
manifest (`profiles/dockuri.json`) by renaming `id`/`name` to
`audit_lifecycle_compaction` while preserving the already-unique URI
`proc://wellmanifest-lifecycle/audit/compaction/v1`, `runtimeRef`
(`src/lifecycle.py:audit_compaction`), closed input schema, and zero-authority
posture. Update `tests/test_dockuri_manifest.py` accordingly.

## Acceptance criteria

- [ ] AC-01: `profiles/dockuri.json` parses strictly, declares `id`/`name` `audit_lifecycle_compaction` with URI `proc://wellmanifest-lifecycle/audit/compaction/v1` and tag `canonical-provider-lifecycle`, removes bare `audit_compaction`, and preserves `grants_execution_authority: false`.
- [ ] AC-02: `tests/test_dockuri_manifest.py` asserts absence of `audit_compaction`, verifies the new metadata, and executes all 7/7 live read-only invocations with zero skips and zero `ruff` errors.
- [ ] AC-03: `./project/governance-check.sh` reports `GOV-PASS`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
