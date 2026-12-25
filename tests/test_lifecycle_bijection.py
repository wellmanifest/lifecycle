"""Tests verifying bijection between Lifecycle DSL profiles and JSON blueprints (l-01)."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lifecycle import embedded_catalog, read_regular_bytes, validate_text
from lifecycle_bijection import check_bijection, check_bijection_files


def _twin_stage_blueprint() -> dict:
    return {
        "schema": "wellmanifest.twin-lifecycle/v1",
        "kind": "lifecycle-blueprint",
        "blueprintId": "twin-reference",
        "initialStage": "concept",
        "stages": [
            {"id": "concept", "terminal": False},
            {"id": "modeled", "terminal": False},
            {"id": "validated", "terminal": False},
            {"id": "released", "terminal": False},
            {"id": "operating", "terminal": False},
            {"id": "evolving", "terminal": False},
            {"id": "retired", "terminal": True},
        ],
        "transitions": [
            {"action": "model", "from": "concept", "to": "modeled", "failClosed": True},
            {"action": "validate", "from": "modeled", "to": "validated", "failClosed": True},
            {"action": "release", "from": "validated", "to": "released", "failClosed": True},
            {"action": "operate", "from": "released", "to": "operating", "failClosed": True},
            {"action": "evolve", "from": "operating", "to": "evolving", "failClosed": True},
            {"action": "stabilize", "from": "evolving", "to": "operating", "failClosed": True},
            {"action": "retire", "from": "operating", "to": "retired", "failClosed": True},
        ],
    }


def _git_branch_blueprint() -> dict:
    return {
        "schema": "wellmanifest.lifecycle-blueprint/v1",
        "blueprintId": "git-branch",
        "initialStage": "absent",
        "stages": [
            {"id": "absent", "terminal": False},
            {"id": "active", "terminal": False},
            {"id": "review", "terminal": False},
            {"id": "closed-unmerged", "terminal": False},
            {"id": "merged", "terminal": False},
            {"id": "archived", "terminal": False},
            {"id": "deleted", "terminal": True},
        ],
        "transitions": [
            {"action": "create", "from": "absent", "to": "active", "failClosed": True},
            {"action": "push", "from": "active", "to": "active", "failClosed": True},
            {"action": "open-pr", "from": "active", "to": "review", "failClosed": True},
            {"action": "archive", "from": "active", "to": "archived", "failClosed": True},
            {"action": "archive", "from": "closed-unmerged", "to": "archived", "failClosed": True},
            {"action": "push", "from": "review", "to": "review", "failClosed": True},
            {"action": "merge-pr", "from": "review", "to": "merged", "failClosed": True},
            {"action": "close-pr", "from": "review", "to": "closed-unmerged", "failClosed": True},
            {"action": "reopen-pr", "from": "closed-unmerged", "to": "review", "failClosed": True},
            {"action": "delete", "from": "merged", "to": "deleted", "failClosed": True},
            {"action": "delete", "from": "archived", "to": "deleted", "failClosed": True},
        ],
        "rejects": [
            {"state": "active", "action": "delete"},
            {"state": "review", "action": "delete"},
            {"state": "closed-unmerged", "action": "delete"},
        ],
    }


def _load_model(relative_path: str, name: str):
    path = ROOT / relative_path
    report = validate_text(
        read_regular_bytes(path).decode("utf-8"),
        source=str(path),
        catalog=embedded_catalog(),
    )
    assert report.valid
    return next(item for item in report.lifecycles if item.name == name)


class LifecycleBijectionTests(unittest.TestCase):
    def test_twin_stage_matches_blueprint_bijection(self) -> None:
        model = _load_model("profiles/wellmanifest-ecosystem.lifecycle", "twin-stage")
        result = check_bijection(model, _twin_stage_blueprint())
        self.assertTrue(result["ok"], result["findings"])
        self.assertTrue(result["initialMatch"])
        self.assertTrue(result["terminalMatch"])
        self.assertEqual(result["findings"], [])

    def test_git_branch_explicit_rejects_match_rejection_matrix(self) -> None:
        model = _load_model("profiles/reference.lifecycle", "git-branch")
        result = check_bijection(model, _git_branch_blueprint())
        self.assertTrue(result["ok"], result["findings"])

        weakened = _git_branch_blueprint()
        weakened["transitions"].append(
            {"action": "delete", "from": "active", "to": "deleted", "failClosed": True}
        )
        bad = check_bijection(model, weakened)
        self.assertFalse(bad["ok"])
        codes = {item["code"] for item in bad["findings"]}
        self.assertIn("LFC-BIJ-006", codes)
        self.assertIn("LFC-BIJ-007", codes)

    def test_detects_initial_terminal_state_target_and_fail_closed_drift(self) -> None:
        model = _load_model("profiles/wellmanifest-ecosystem.lifecycle", "twin-stage")

        bad_initial = copy.deepcopy(_twin_stage_blueprint())
        bad_initial["initialStage"] = "modeled"
        self.assertIn("LFC-BIJ-001", {f["code"] for f in check_bijection(model, bad_initial)["findings"]})

        bad_terminal = copy.deepcopy(_twin_stage_blueprint())
        bad_terminal["stages"][5]["terminal"] = True
        self.assertIn("LFC-BIJ-002", {f["code"] for f in check_bijection(model, bad_terminal)["findings"]})

        bad_stage = copy.deepcopy(_twin_stage_blueprint())
        bad_stage["stages"].append({"id": "archived", "terminal": False})
        self.assertIn("LFC-BIJ-003", {f["code"] for f in check_bijection(model, bad_stage)["findings"]})

        bad_target = copy.deepcopy(_twin_stage_blueprint())
        bad_target["transitions"][0]["to"] = "validated"
        self.assertIn("LFC-BIJ-005", {f["code"] for f in check_bijection(model, bad_target)["findings"]})

        not_closed = copy.deepcopy(_twin_stage_blueprint())
        not_closed["transitions"][0]["failClosed"] = False
        self.assertIn("LFC-BIJ-008", {f["code"] for f in check_bijection(model, not_closed)["findings"]})

    def test_rejects_duplicate_json_keys_and_duplicate_transitions(self) -> None:
        model = _load_model("profiles/wellmanifest-ecosystem.lifecycle", "twin-stage")
        dup_tr = copy.deepcopy(_twin_stage_blueprint())
        dup_tr["transitions"].append(copy.deepcopy(dup_tr["transitions"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate blueprint transition"):
            check_bijection(model, dup_tr)

        with tempfile.TemporaryDirectory() as tmp:
            bp_file = Path(tmp) / "dup.json"
            bp_file.write_text('{"blueprintId":"a","blueprintId":"b"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                check_bijection_files(
                    ROOT / "profiles/wellmanifest-ecosystem.lifecycle",
                    "twin-stage",
                    bp_file,
                )

    def test_check_bijection_files_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bp_file = Path(tmp) / "blueprint.json"
            bp_file.write_text(json.dumps(_twin_stage_blueprint()), encoding="utf-8")
            result = check_bijection_files(
                ROOT / "profiles/wellmanifest-ecosystem.lifecycle",
                "twin-stage",
                bp_file,
            )
            self.assertTrue(result["ok"])


if __name__ == "__main__":
    unittest.main()
