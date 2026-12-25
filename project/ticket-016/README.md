# Ticket 016: Verify bijection between lifecycle profile and JSON blueprint (l-01)

- **ID**: ticket-016
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-25

## Goal and scope

Scope task `wellmanifest/lifecycle/l-01`. Add dependency-free
`src/lifecycle_bijection.py` (keeping `src/lifecycle.py` untouched at 499 lines)
and `tests/test_lifecycle_bijection.py` to verify exact bijection between a
Lifecycle DSL profile and its JSON blueprint representation across initial state,
terminal states, stages, events, transitions, `failClosed` discipline, and the
full `(state, event)` rejection matrix.

## Acceptance criteria

- [x] AC-01: `twin-stage` matches the `wellmanifest.twin-lifecycle/v1` blueprint shape (`initialStage`, `terminal`, stages, events, transitions, rejection matrix).
- [x] AC-02: Explicit DSL `REJECT` pairs in `git-branch` are verified against the blueprint rejection matrix and fail closed (`LFC-BIJ-006`, `LFC-BIJ-007`) if allowed by a blueprint.
- [x] AC-03: Negative cases reject initial/terminal/stage/target drift, non-`failClosed` transitions, duplicate transitions, and duplicate JSON keys.
- [x] AC-04: `unittest` and `./project/governance-check.sh --actor agent` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
