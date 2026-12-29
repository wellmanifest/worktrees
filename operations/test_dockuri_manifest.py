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

    def test_all_six_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(OPS_DIR) not in sys.path:
            sys.path.insert(0, str(OPS_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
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

        planned = resolved["worktrees_plan"](
            repository="wellmanifest/worktrees",
            repository_name="worktrees",
            ticket="ticket-001",
            slug="demo",
            primary_checkout="/srv/repo",
        )
        classified = resolved["worktrees_classify_path"](
            path=planned["worktreePath"],
            primary_checkout="/srv/repo",
            repository_name="worktrees",
            branch=planned["branch"],
        )
        self.assertEqual(classified["classification"], "canonical-v5")
        raw = b"worktree /srv/repo\nHEAD " + b"a" * 40 + b"\nbranch refs/heads/main\n\n"
        parsed = resolved["worktrees_parse_porcelain"](raw)
        self.assertEqual(len(parsed), 1)
        inv = resolved["worktrees_inventory"](
            repository="wellmanifest/worktrees",
            repository_name="worktrees",
            primary_checkout="/srv/repo",
            registered=parsed,
        )
        self.assertEqual(resolved["worktrees_validate_inventory"](inv), [])
        self.assertEqual(resolved["worktrees_strict_json_loads"]('{"ok": true}'), {"ok": True})


if __name__ == "__main__":
    unittest.main()
