# Ticket 014: Add goal.yaml and align VERSION for governed release lifecycle

- **ID**: ticket-014
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-07

## Goal and scope

To be completed from human-owned input.

## Acceptance criteria

- [ ] AC-01: Scope is approved by a human owner.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

Fixes #16

## Verification
- `wellman.python_pack_checker.check_python_pack` -> `[]`
- `./project/governance-check.sh --actor ci --base origin/main --head HEAD` -> `GOV-PASS`
