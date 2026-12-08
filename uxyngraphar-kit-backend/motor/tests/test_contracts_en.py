"""Tests for canonical English public contracts (API, CLI, MCP, Flow) and Spanish 1.x aliases."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
import api_aliases
import cli_aliases
import generate
import mcp_tools
import mcp_aliases
import panel
import uxyngraphar


class TestContractsEn(unittest.TestCase):
    def test_cli_aliases_normalization(self):
        lang, rest = cli_aliases.extract_lang_flag(["--lang", "en", "verify", "--format", "json", "--jobs", "4"])
        self.assertEqual(lang, "en")
        self.assertEqual(cli_aliases.normalize_argv(rest), ["verify", "--format", "json", "--jobs", "4"])
        self.assertEqual(
            cli_aliases.normalize_argv(["desinstalar", "--alcance", "herramienta", "--simular", "--si"]),
            ["uninstall", "--scope", "tool", "--dry-run", "--yes"],
        )
        self.assertEqual(cli_aliases.normalize_argv(["usar", "anterior"]), ["use", "previous"])
        self.assertEqual(
            cli_aliases.normalize_argv(["flujo", "--modo", "trabajar_con", "--trabajar-con", "demo"]),
            ["flow", "--mode", "work_with", "--work-with", "demo"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["pieza", "demo", "agregar", "proceso"]),
            ["piece", "demo", "add", "proceso"],
        )
        self.assertEqual(cli_aliases.normalize_argv(["_autocomprobar"]), ["_self-check"])
        self.assertEqual(cli_aliases.normalize_argv(["_casa", "migrar"]), ["_home", "migrate"])

    def test_cli_self_check_english_runs(self):
        self.assertEqual(uxyngraphar.main(["_self-check"]), 0)

    def test_api_aliases_mapping_and_special_guards(self):
        self.assertTrue(api_aliases.is_import_path("/api/catalog/import"))
        self.assertTrue(api_aliases.is_import_path("/api/catalogo/importar"))
        self.assertTrue(api_aliases.is_uninstall_path("/api/tool/uninstall"))
        self.assertTrue(api_aliases.is_uninstall_path("/api/herramienta/desinstalar"))
        self.assertEqual(api_aliases.resolve_handler_path("/api/mis-sistemas"), "/api/my-systems")

    def test_panel_en_routes_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HOME": tmp}):
                srv, token = panel.crear_servidor(0, inactividad=None)
                port = srv.server_address[1]
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    headers = {"X-Uxyn-Token": token}
                    for path in ("/api/session", "/api/tool", "/api/projects", "/api/flows"):
                        req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers)
                        with urllib.request.urlopen(req, timeout=3) as r:
                            self.assertEqual(r.status, 200)
                            self.assertIn("ok", json.loads(r.read()))
                    req_code = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/code", data=b"{}", method="POST",
                        headers={**headers, "Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req_code, timeout=3) as r:
                        payload = json.loads(r.read())["ok"]
                        code = payload.get("code") or payload.get("codigo")
                    req_redeem = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/redeem",
                        data=json.dumps({"code": code}).encode("utf-8"), method="POST",
                        headers={"Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req_redeem, timeout=3) as r:
                        self.assertEqual(r.status, 200)
                finally:
                    srv.shutdown()
                    srv.server_close()

    def test_mcp_aliases_and_confirmation_phrases(self):
        self.assertEqual(mcp_aliases.resolve_tool_name("buscar_sistemas"), "search_systems")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("INSTALAR a,b"), "INSTALL a,b")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("ACTUALIZAR TODOS;FORZAR"), "UPDATE ALL;FORCE")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("QUITAR demo;TRABAJO"), "REMOVE demo;WORK")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("REPARAR"), "REPAIR")
        self.assertEqual(
            mcp_aliases.normalize_confirmation_phrase("CAMBIAR_FLUJO modo,secuencia"),
            "CHANGE_FLOW mode,sequence",
        )
        self.assertTrue(mcp_tools.call_tool("mcp_guide", {}))

    def test_flow_dual_read_en_and_es(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            flow_path = root / ".uxyngraphar" / "flujo.uxyn.json"
            flow_path.parent.mkdir(parents=True)
            flow_path.write_text(json.dumps({
                "format": 1, "mode": "work_with", "read_by_default": ["a"],
                "work_with": "b", "sequence": ["a", "b"], "conflicts": "ask",
            }), encoding="utf-8")
            parsed = generate.leer_flujo(root)
            self.assertEqual(parsed["formato"], 1)
            self.assertEqual(parsed["modo"], "trabajar_con")
            self.assertEqual(parsed["leer_por_defecto"], ["a"])
            self.assertEqual(parsed["trabajar_con"], "b")
            self.assertEqual(parsed["secuencia"], ["a", "b"])
            self.assertEqual(parsed["conflictos"], "preguntar")

    def test_internal_wire_is_english(self):
        from modules.cli.application.cli_parser import build_parser
        from modules.device.application.mcp_tools_core import TOOLS

        parser = build_parser()
        self.assertIn("catalog", parser.comandos)
        self.assertIn("linker", parser.comandos)
        self.assertNotIn("catalogo", parser.comandos)
        self.assertNotIn("vinculador", parser.comandos)
        names = {t["name"] for t in TOOLS}
        self.assertIn("search_systems", names)
        self.assertNotIn("buscar_sistemas", names)


if __name__ == "__main__":
    unittest.main()
