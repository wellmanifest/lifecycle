# Ticket 017: Repair main branch CI

- **ID**: ticket-017
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

The `lifecycle-ci` run on `main` has failed since at least 2026-12-07 for three reasons:

1. `ci.yml` calls the governance workflow of new-project 0.14.1 (`3549d21`), which rejects
   the manifest of the adopted 0.20.32.
2. The check on `main` names `project/TICKETS.md` as a changed file. The gate then reports a
   change without content (GOV-MATERIAL-001). new-project removed the same fallback from its
   own workflow in its ticket-237.
3. The merged tickets 011, 013, 014 and 016 still have the status IN_PROGRESS, so 011 and 013
   overlap (GOV-WORKSTREAM-004).

## Acceptance criteria

- [x] AC-01: The called workflow has the revision from `.governance/manifest.lock.json`.
- [x] AC-02: On a fresh clone the governance check for `main` passes on Linux and the tests pass.
- [x] AC-03: The four merged tickets are DONE and no active scopes overlap.

NOT covered: the nightly `new-project-governance` run. It has the same fallback, but it is a
managed file, so only an upgrade of the adopted standard can repair it.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
