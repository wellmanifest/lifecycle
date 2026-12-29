# SPDX-License-Identifier: Apache-2.0
"""Conformance and live read-only invocation tests for profiles/dockuri.json."""

from __future__ import annotations

import importlib
import inspect
import json
import re
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
MANIFEST_PATH = ROOT / "profiles" / "dockuri.json"
SECRET_PATTERN = re.compile(
    r"(?:"
    + "gh"
    + r"p_|"
    + "github_"
    + r"pat_|"
    + "sk"
    + r"-[A-Za-z0-9_-]{12,}|"
    + "AK"
    + r"IA[0-9A-Z]{16}|"
    + "PRIV"
    + r"ATE KEY|"
    + r"bearer\s+[A-Za-z0-9._-]{16,})",
    re.IGNORECASE,
)


def _load_strict(path: Path) -> dict:
    def unique_object(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    raise AssertionError(f"unsupported schema type: {expected!r}")


def _validate_subset(instance: Any, schema: dict[str, Any], path: str = "$") -> None:
    if "const" in schema:
        expected = schema["const"]
        if type(instance) is not type(expected) or instance != expected:
            raise ValueError(f"{path}: expected const {expected!r}, got {instance!r}")
    if "enum" in schema and not any(
        type(instance) is type(opt) and instance == opt for opt in schema["enum"]
    ):
        raise ValueError(f"{path}: {instance!r} not in enum {schema['enum']!r}")
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_matches_type(instance, t) for t in types):
            raise ValueError(f"{path}: expected type {types!r}, got {type(instance).__name__}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            raise ValueError(f"{path}: length {len(instance)} < minLength {schema['minLength']}")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            raise ValueError(f"{path}: {instance!r} does not match pattern {schema['pattern']!r}")
    if (
        isinstance(instance, (int, float))
        and not isinstance(instance, bool)
        and "minimum" in schema
        and instance < schema["minimum"]
    ):
        raise ValueError(f"{path}: {instance} < minimum {schema['minimum']}")
    if isinstance(instance, list) and "items" in schema:
        item_schema = schema["items"]
        for idx, item in enumerate(instance):
            _validate_subset(item, item_schema, f"{path}[{idx}]")
    if isinstance(instance, dict):
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            raise ValueError(f"{path}: property count {len(instance)} < minProperties {schema['minProperties']}")
        for req in schema.get("required", []):
            if req not in instance:
                raise ValueError(f"{path}: missing required key {req!r}")
        props = schema.get("properties", {})
        pat_props = schema.get("patternProperties", {})
        for key, value in instance.items():
            matched = False
            if key in props:
                _validate_subset(value, props[key], f"{path}.{key}")
                matched = True
            for pattern, sub_schema in pat_props.items():
                if re.search(pattern, key) is not None:
                    _validate_subset(value, sub_schema, f"{path}.{key}")
                    matched = True
            if not matched and schema.get("additionalProperties") is False:
                raise ValueError(f"{path}: unexpected additional property {key!r}")


def _validate_schema(instance: Any, schema: dict[str, Any]) -> None:
    try:
        from jsonschema import Draft202012Validator
    except ModuleNotFoundError:
        _validate_subset(instance, schema)
        return
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(instance)


def _validation_error_types() -> tuple[type[Exception], ...]:
    try:
        from jsonschema import ValidationError
    except ModuleNotFoundError:
        return (ValueError,)
    return (ValueError, ValidationError)


def _sample_blueprint() -> dict[str, Any]:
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


class LifecycleDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-lifecycle")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/lifecycle")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 7)
        ids = [op["id"] for op in ops]
        uris = [op["uri"] for op in ops]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(uris), len(set(uris)))

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-lifecycle/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)

        by_id = {op["id"]: op for op in ops}
        self.assertNotIn("audit_compaction", ids)
        self.assertIn("audit_lifecycle_compaction", ids)
        audit_op = by_id["audit_lifecycle_compaction"]
        self.assertEqual(audit_op["name"], "audit_lifecycle_compaction")
        self.assertEqual(audit_op["uri"], "proc://wellmanifest-lifecycle/audit/compaction/v1")
        self.assertEqual(audit_op["runtimeRef"], "src/lifecycle.py:audit_compaction")
        self.assertIn("canonical-provider-lifecycle", audit_op["tags"])

    def test_all_seven_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(SRC_DIR) not in sys.path:
            sys.path.insert(0, str(SRC_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("src/"), rel_path)
            mod_name = rel_path.removeprefix("src/").removesuffix(".py").replace("/", ".")
            module = importlib.import_module(mod_name)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            declared = set(op["inputSchema"]["properties"])
            required = set(op["inputSchema"]["required"])
            self.assertTrue(required.issubset(params))
            self.assertTrue(declared.issubset(params))
            resolved[op["id"]] = target

        # 7/7 live read-only/synthetic invocations
        cat = resolved["embedded_catalog"]()
        self.assertTrue(cat)

        cat_file = resolved["load_catalog"](ROOT / "errors" / "catalog.json")
        self.assertEqual(len(cat_file), len(cat))

        ref_path = ROOT / "profiles" / "reference.lifecycle"
        ref_text = ref_path.read_text(encoding="utf-8")

        rep_text = resolved["validate_text"](ref_text, source="reference.lifecycle", catalog=cat)
        self.assertTrue(rep_text.valid)

        rep_path = resolved["validate_path"](ref_path, catalog=cat)
        self.assertTrue(rep_path.valid)

        audit_text = resolved["audit_lifecycle_compaction"](ref_text, source="reference.lifecycle", catalog=cat)
        self.assertTrue(audit_text["valid"])

        audit_file = resolved["audit_path"](ref_path, catalog=cat)
        self.assertTrue(audit_file["valid"])

        bij = resolved["check_bijection"](rep_path.lifecycles[0], _sample_blueprint())
        self.assertIsInstance(bij, dict)
        self.assertIn("findings", bij)

    def test_all_seven_output_schemas_are_closed_and_validate_live_outputs(self) -> None:
        if str(SRC_DIR) not in sys.path:
            sys.path.insert(0, str(SRC_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        by_id = {op["id"]: op for op in manifest["operations"]}
        self.assertEqual(
            set(by_id),
            {
                "embedded_catalog",
                "load_catalog",
                "validate_text",
                "validate_path",
                "audit_lifecycle_compaction",
                "audit_path",
                "check_bijection",
            },
        )
        for op_id, op in by_id.items():
            out_schema = op["outputSchema"]
            self.assertEqual(out_schema["type"], "object", op_id)
            self.assertIs(out_schema["additionalProperties"], False, op_id)
            self.assertTrue(
                bool(out_schema.get("properties")) or bool(out_schema.get("patternProperties")),
                op_id,
            )

        err_types = _validation_error_types()

        import lifecycle
        import lifecycle_bijection

        # 1 & 2. embedded_catalog and load_catalog
        cat = lifecycle.embedded_catalog()
        cat_dict = {k: v._asdict() for k, v in cat.items()}
        emb_schema = by_id["embedded_catalog"]["outputSchema"]
        _validate_schema(cat_dict, emb_schema)
        with self.assertRaises(err_types):
            _validate_schema({**cat_dict, "BAD-KEY": {"code": "BAD-KEY", "severity": "ERROR", "message": "bad"}}, emb_schema)
        first_key, first_val = next(iter(cat_dict.items()))
        with self.assertRaises(err_types):
            _validate_schema({**cat_dict, first_key: {**first_val, "extra": True}}, emb_schema)

        cat_file_dict = {k: v._asdict() for k, v in lifecycle.load_catalog(ROOT / "errors" / "catalog.json").items()}
        _validate_schema(cat_file_dict, by_id["load_catalog"]["outputSchema"])

        # 3 & 4. validate_text (valid + invalid diagnostic path) and validate_path
        ref_path = ROOT / "profiles" / "reference.lifecycle"
        ref_text = ref_path.read_text(encoding="utf-8")
        vt_schema = by_id["validate_text"]["outputSchema"]
        vt_out = lifecycle.validate_text(ref_text, source="reference.lifecycle", catalog=cat).as_dict()
        _validate_schema(vt_out, vt_schema)
        vt_bad = lifecycle.validate_text("not a valid lifecycle", source="invalid.lifecycle", catalog=cat).as_dict()
        self.assertEqual(vt_bad["status"], "invalid")
        self.assertTrue(vt_bad["diagnostics"])
        _validate_schema(vt_bad, vt_schema)
        with self.assertRaises(err_types):
            _validate_schema({**vt_out, "status": "accepted"}, vt_schema)
        with self.assertRaises(err_types):
            _validate_schema({**vt_out, "extra": True}, vt_schema)

        rep_path = lifecycle.validate_path(ref_path, catalog=cat)
        _validate_schema(rep_path.as_dict(), by_id["validate_path"]["outputSchema"])

        # 5 & 6. audit_lifecycle_compaction and audit_path
        ac_schema = by_id["audit_lifecycle_compaction"]["outputSchema"]
        ac_out = lifecycle.audit_compaction(ref_text, source="reference.lifecycle", catalog=cat)
        _validate_schema(ac_out, ac_schema)
        with self.assertRaises(err_types):
            _validate_schema({**ac_out, "schema": "lifecycle.compaction-audit/v2"}, ac_schema)
        with self.assertRaises(err_types):
            _validate_schema({**ac_out, "extra": True}, ac_schema)

        ap_out = lifecycle.audit_path(ref_path, catalog=cat)
        _validate_schema(ap_out, by_id["audit_path"]["outputSchema"])

        # 7. check_bijection
        bij_schema = by_id["check_bijection"]["outputSchema"]
        bij_out = lifecycle_bijection.check_bijection(rep_path.lifecycles[0], _sample_blueprint())
        _validate_schema(bij_out, bij_schema)
        with self.assertRaises(err_types):
            _validate_schema({**bij_out, "extra": True}, bij_schema)
        with self.assertRaises(err_types):
            _validate_schema({**bij_out, "findings": [{"code": "BAD-001", "detail": "forged"}]}, bij_schema)


if __name__ == "__main__":
    unittest.main()
