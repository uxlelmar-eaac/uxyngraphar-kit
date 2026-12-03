"""Tests for canonical English public contracts (API, CLI, MCP, Flow, Installer) and Spanish 1.x aliases."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import _rutas  # noqa: F401
import api_aliases
import cli_aliases
import generar
import herramientas_mcp
import mcp_aliases
import panel
import uxyngraphar


class TestContractsEn(unittest.TestCase):
    def test_cli_aliases_normalization(self):
        lang, rest = cli_aliases.extract_lang_flag(["--lang", "en", "verify", "--format", "json", "--jobs", "4"])
        self.assertEqual(lang, "en")
        norm = cli_aliases.normalize_argv(rest)
        self.assertEqual(norm, ["verificar", "--formato", "json", "--trabajos", "4"])

        self.assertEqual(
            cli_aliases.normalize_argv(["uninstall", "--scope", "tool", "--dry-run", "--yes"]),
            ["desinstalar", "--alcance", "herramienta", "--simular", "--si"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["use", "previous"]),
            ["usar", "anterior"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["flow", "--mode", "work_with", "--work-with", "demo"]),
            ["flujo", "--modo", "trabajar_con", "--trabajar-con", "demo"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["piece", "demo", "add", "proceso"]),
            ["pieza", "demo", "agregar", "proceso"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["_self-check"]),
            ["_autocomprobar"],
        )
        self.assertEqual(
            cli_aliases.normalize_argv(["_home", "migrate"]),
            ["_casa", "migrar"],
        )

    def test_cli_self_check_english_runs(self):
        rc = uxyngraphar.main(["_self-check"])
        self.assertEqual(rc, 0)

    def test_api_aliases_mapping_and_special_guards(self):
        self.assertTrue(api_aliases.is_import_path("/api/catalog/import"))
        self.assertTrue(api_aliases.is_import_path("/api/catalogo/importar"))
        self.assertTrue(api_aliases.is_uninstall_path("/api/tool/uninstall"))
        self.assertTrue(api_aliases.is_uninstall_path("/api/herramienta/desinstalar"))
        self.assertEqual(api_aliases.resolve_handler_path("/api/my-systems"), "/api/mis-sistemas")
        self.assertEqual(api_aliases.canonical_path("/api/mis-sistemas"), "/api/my-systems")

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

                    # /api/code -> /api/redeem flow with EN paths and EN payload key
                    req_code = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/code",
                        data=b"{}",
                        method="POST",
                        headers={**headers, "Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req_code, timeout=3) as r:
                        code = json.loads(r.read())["ok"]["codigo"]
                    req_redeem = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/redeem",
                        data=json.dumps({"code": code}).encode("utf-8"),
                        method="POST",
                        headers={"Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req_redeem, timeout=3) as r:
                        self.assertEqual(r.status, 200)
                finally:
                    srv.shutdown()
                    srv.server_close()

    def test_mcp_aliases_and_confirmation_phrases(self):
        self.assertEqual(mcp_aliases.resolve_tool_name("search_systems"), "buscar_sistemas")
        self.assertEqual(mcp_aliases.resolve_tool_name("buscar_sistemas"), "buscar_sistemas")
        self.assertEqual(mcp_aliases.resolve_prompt_name("connect_project"), "conectar_proyecto")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("INSTALL a,b"), "INSTALAR a,b")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("UPDATE ALL;FORCE"), "ACTUALIZAR TODOS;FORZAR")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("REMOVE demo;WORK"), "QUITAR demo;TRABAJO")
        self.assertEqual(mcp_aliases.normalize_confirmation_phrase("REPAIR"), "REPARAR")
        self.assertEqual(
            mcp_aliases.normalize_confirmation_phrase("CHANGE_FLOW mode,sequence"),
            "CAMBIAR_FLUJO modo,secuencia",
        )
        # Live MCP call via EN tool name
        out = herramientas_mcp.llamar("mcp_guide", {})
        self.assertTrue(out)

    def test_flow_dual_read_en_and_es(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            flow_path = root / ".uxyngraphar" / "flujo.uxyn.json"
            flow_path.parent.mkdir(parents=True)
            flow_path.write_text(json.dumps({
                "format": 1,
                "mode": "work_with",
                "read_by_default": ["a"],
                "work_with": "b",
                "sequence": ["a", "b"],
                "conflicts": "ask",
            }), encoding="utf-8")
            parsed = generar.leer_flujo(root)
            self.assertEqual(parsed["formato"], 1)
            self.assertEqual(parsed["modo"], "trabajar_con")
            self.assertEqual(parsed["leer_por_defecto"], ["a"])
            self.assertEqual(parsed["trabajar_con"], "b")
            self.assertEqual(parsed["secuencia"], ["a", "b"])
            self.assertEqual(parsed["conflictos"], "preguntar")
            self.assertIsNone(parsed["preset"])


if __name__ == "__main__":
    unittest.main()
