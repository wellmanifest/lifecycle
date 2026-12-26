# Ticket 018: Adopt new-project 0.20.185

- **ID**: ticket-018
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-26

## Goal and scope

This ticket upgrades the governance standard from 0.20.32 to 0.20.185. It replaces the empty
local scaffold ticket-015, which had no writer lease and was retired with the owner's consent.

The 0.20.185 allocator fails in a repository that still has the 0.20.32 activity module and a
terminal receipt registry. The published 0.20.184 allocator therefore reserved this ticket.

The nightly `new-project-governance` run always fails with 0.20.32, because its workflow names
a ticket carrier as a changed file. The new version does not. `goal governance adopt --upgrade`
wrote the managed files and the lock.

The new gate does not accept a conditional reusable caller in `ci.yml`. The job therefore moves,
with the same conditions, to `.github/workflows/governance.yml`.

## Acceptance criteria

- [x] AC-01: `goal governance adopt --check` reports no drift from 0.20.185.
- [x] AC-02: The governance, required-checks and agent-host gates pass.
- [x] AC-03: The product tests pass; no product file changes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
