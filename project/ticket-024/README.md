# Ticket 024: Close all seven DockURI v1 outputSchema contracts and add live Draft 2020-12 tests

- **ID**: ticket-024
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

Close all seven `outputSchema` contracts in `profiles/dockuri.json` (`additionalProperties: false`, exact required keys, `patternProperties` for diagnostic catalogs, `const`/enum bounds, without modifying `src/` or granting execution authority) and verify all seven live outputs with Draft 2020-12 conformance + negative rejection tests in `tests/test_dockuri_manifest.py`.

## Acceptance criteria

- [x] AC-01: `python3 -m json.tool profiles/dockuri.json >/dev/null` passed (`JSON OK`).
- [x] AC-02: `ruff check tests/test_dockuri_manifest.py` passed (`All checks passed!`) and `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q` passed (`51` tests OK, `0` skips, live `jsonschema` Draft 2020-12 validation + negative rejections).
- [x] AC-03: `./project/governance-check.sh` passed (`GOV-PASS: passed (0 errors, 1 warnings)` pre-existing `GOV-WORKSTREAM-005`), `wellman check` reported `0` errors (`2` pre-existing warnings), and `GOV-PATH-001` returned `0` matches.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 10 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
