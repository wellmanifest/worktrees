# SPDX-License-Identifier: Apache-2.0
"""Conformance and live read-only invocation tests for operations/dockuri.json."""

from __future__ import annotations

import importlib
import inspect
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS_DIR = ROOT / "operations"
MANIFEST_PATH = OPS_DIR / "dockuri.json"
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


def _matches_type(value: object, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return type(value) is bool
    if expected == "integer":
        return type(value) is int
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    raise AssertionError(f"unsupported JSON type: {expected!r}")


def _assert_matches_schema(value: object, schema: dict, path: str = "$") -> None:
    if "const" in schema and (type(value) is not type(schema["const"]) or value != schema["const"]):
        raise AssertionError(f"{path}: expected const {schema['const']!r}, got {value!r}")
    if "enum" in schema and not any(type(value) is type(item) and value == item for item in schema["enum"]):
        raise AssertionError(f"{path}: value {value!r} not in enum {schema['enum']!r}")
    expected_type = schema.get("type")
    if expected_type is not None:
        allowed = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_matches_type(value, item) for item in allowed):
            raise AssertionError(f"{path}: expected type {allowed!r}, got {type(value).__name__}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for req_key in schema.get("required", []):
            if req_key not in value:
                raise AssertionError(f"{path}: missing required key {req_key!r}")
        additional = schema.get("additionalProperties", True)
        if additional is False:
            extras = sorted(set(value) - set(properties))
            if extras:
                raise AssertionError(f"{path}: unexpected extra keys {extras!r}")
        elif isinstance(additional, dict):
            for key, item_value in value.items():
                if key not in properties:
                    _assert_matches_schema(item_value, additional, f"{path}.{key}")
        for key, prop_schema in properties.items():
            if key in value:
                _assert_matches_schema(value[key], prop_schema, f"{path}.{key}")
    elif isinstance(value, list):
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                _assert_matches_schema(item, item_schema, f"{path}[{idx}]")
    elif isinstance(value, str):
        min_length = schema.get("minLength")
        if min_length is not None and len(value) < min_length:
            raise AssertionError(f"{path}: expected minLength {min_length}, got {len(value)}")
    elif type(value) is int:
        minimum = schema.get("minimum")
        if minimum is not None and value < minimum:
            raise AssertionError(f"{path}: expected minimum {minimum}, got {value}")


class WorktreesDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-worktrees")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/worktrees")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 6)
        self.assertEqual(len({op["id"] for op in ops}), 6)
        self.assertEqual(len({op["uri"] for op in ops}), 6)

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-worktrees/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)

            output_schema = op.get("outputSchema")
            self.assertIsInstance(output_schema, dict)
            self.assertTrue(output_schema)
            if output_schema.get("type") == "object":
                additional = output_schema.get("additionalProperties")
                self.assertTrue(additional is False or (isinstance(additional, dict) and bool(additional)))
            elif output_schema.get("type") == "array":
                items = output_schema.get("items")
                self.assertIsInstance(items, dict)
                self.assertTrue(items)
            else:
                self.fail(f"{op['id']}: unexpected outputSchema type {output_schema.get('type')!r}")

    def test_all_six_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(OPS_DIR) not in sys.path:
            sys.path.insert(0, str(OPS_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
        schemas: dict[str, dict] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("operations/"), rel_path)
            mod_name = rel_path.removeprefix("operations/").removesuffix(".py")
            module = importlib.import_module(mod_name)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            self.assertTrue(set(op["inputSchema"]["required"]).issubset(params))
            self.assertTrue(set(op["inputSchema"]["properties"]).issubset(params))
            resolved[op["id"]] = target
            schemas[op["id"]] = op["outputSchema"]

        planned = resolved["worktrees_plan"](
            repository="wellmanifest/worktrees",
            repository_name="worktrees",
            ticket="ticket-001",
            slug="demo",
            primary_checkout="/srv/repo",
        )
        _assert_matches_schema(planned, schemas["worktrees_plan"])

        classified = resolved["worktrees_classify_path"](
            path=planned["worktreePath"],
            primary_checkout="/srv/repo",
            repository_name="worktrees",
            branch=planned["branch"],
        )
        self.assertEqual(classified["classification"], "canonical-v5")
        _assert_matches_schema(classified, schemas["worktrees_classify_path"])

        raw = b"worktree /srv/repo\nHEAD " + b"a" * 40 + b"\nbranch refs/heads/main\n\n"
        parsed = resolved["worktrees_parse_porcelain"](raw)
        self.assertEqual(len(parsed), 1)
        _assert_matches_schema(parsed, schemas["worktrees_parse_porcelain"])

        inv = resolved["worktrees_inventory"](
            repository="wellmanifest/worktrees",
            repository_name="worktrees",
            primary_checkout="/srv/repo",
            registered=parsed,
        )
        _assert_matches_schema(inv, schemas["worktrees_inventory"])

        valid_errors = resolved["worktrees_validate_inventory"](inv)
        self.assertEqual(valid_errors, [])
        _assert_matches_schema(valid_errors, schemas["worktrees_validate_inventory"])
        invalid_errors = resolved["worktrees_validate_inventory"]({})
        self.assertTrue(invalid_errors)
        _assert_matches_schema(invalid_errors, schemas["worktrees_validate_inventory"])

        loaded = resolved["worktrees_strict_json_loads"]('{"ok": true, "nested": {"n": 1}}')
        self.assertEqual(loaded, {"ok": True, "nested": {"n": 1}})
        _assert_matches_schema(loaded, schemas["worktrees_strict_json_loads"])

    def test_schema_validator_rejects_extra_keys_and_invalid_items(self) -> None:
        closed_obj = {
            "type": "object",
            "additionalProperties": False,
            "required": ["classification"],
            "properties": {"classification": {"type": "string", "enum": ["primary", "unknown"]}},
        }
        with self.assertRaises(AssertionError):
            _assert_matches_schema({"classification": "primary", "extra": 1}, closed_obj)
        with self.assertRaises(AssertionError):
            _assert_matches_schema({"classification": "bad"}, closed_obj)
        with self.assertRaises(AssertionError):
            _assert_matches_schema([1], {"type": "array", "items": {"type": "string", "minLength": 1}})


if __name__ == "__main__":
    unittest.main()
