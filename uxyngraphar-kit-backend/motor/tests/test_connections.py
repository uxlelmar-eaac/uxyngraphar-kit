"""Conexiones (agentes ↔ proyectos) y el servidor MCP de solo lectura."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
import connections
import generate
import mcp_server


def proyecto(raiz: Path) -> Path:
    sis = raiz / ".uxyngraphar" / "sistemas-de-gobernanza" / "demo"
    sis.mkdir(parents=True)
    (sis / "sistema.uxyn.json").write_text(json.dumps({"id": "demo", "version": "1.0.0", "titulo": "Demo", "descripcion": "d",
                                                  "activacion": ["demo"]}), encoding="utf-8")
    (sis / "readme.uxyn.md").write_text("# Demo\n", encoding="utf-8")
    (sis / "limites.uxyn.md").write_text("límites\n", encoding="utf-8")
    (raiz / ".uxyngraphar" / "flujo.uxyn.json").write_text('{"modo": "manual"}', encoding="utf-8")
    return raiz


class PruebasConexiones(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.inicio = base / "inicio"
        self.inicio.mkdir()
        self.p = proyecto(base / "app")
        parche = mock.patch.dict(os.environ, {"UXYNGRAPHAR_INICIO_AGENTES": str(self.inicio)})
        parche.start()
        self.addCleanup(parche.stop)
        connections.kit_home.escribir_json(connections.ESTADO, {})

    def test_detectar_por_carpeta(self):
        import local_ai
        (self.inicio / ".gemini").mkdir()
        with mock.patch.object(ia_local, "ejecutable", return_value=None):
            self.assertTrue(connections.detectar("gemini"))
            self.assertFalse(connections.detectar("cursor"))

    def test_conectar_y_desconectar_respeta_lo_de_la_persona(self):
        cfg = self.p / ".mcp.json"
        cfg.write_text(json.dumps({"mcpServers": {"otro": {"command": "x"}}, "extra": 1}), encoding="utf-8")
        r = connections.conectar("claude", [str(self.p)])
        self.assertTrue(r[0]["mcp"].endswith(".mcp.json"))
        datos = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertEqual(datos["mcpServers"]["otro"], {"command": "x"})
        self.assertEqual(datos["mcpServers"]["uxyngraphar"]["args"][-1], "mcp")
        self.assertIn(generate.INICIO, (self.p / "CLAUDE.md").read_text(encoding="utf-8"))
        resumen = {a["id"]: a for a in connections.resumen([str(self.p)])}
        self.assertEqual(resumen["claude"]["proyectos"], [str(self.p.resolve())])
        self.assertEqual(resumen["cursor"]["proyectos"], [])
        connections.desconectar("claude", [str(self.p)])
        datos = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertEqual(datos, {"mcpServers": {"otro": {"command": "x"}}, "extra": 1})

    def test_gemini_crea_y_quita_su_archivo_y_copilot_usa_servers(self):
        connections.conectar("gemini", [str(self.p)])
        connections.conectar("copilot", [str(self.p)])
        self.assertIn(generate.INICIO, (self.p / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertIn("uxyngraphar", json.loads((self.p / ".gemini/settings.json").read_text())["mcpServers"])
        vscode = json.loads((self.p / ".vscode/mcp.json").read_text())
        self.assertEqual(vscode["servers"]["uxyngraphar"]["type"], "stdio")
        connections.desconectar("gemini", [str(self.p)])
        self.assertFalse((self.p / "GEMINI.md").exists())
        self.assertFalse((self.p / ".gemini/settings.json").exists())

    def test_codex_bloque_global_marcado(self):
        toml = self.inicio / ".codex" / "config.toml"
        toml.parent.mkdir()
        toml.write_text('model = "o3"\n', encoding="utf-8")
        connections.conectar("codex", [str(self.p)])
        connections.conectar("codex", [str(self.p)])
        texto = toml.read_text(encoding="utf-8")
        self.assertEqual(texto.count("[mcp_servers.uxyngraphar]"), 1)
        self.assertTrue(texto.startswith('model = "o3"'))
        connections.desconectar("codex", [str(self.p)])
        self.assertEqual(toml.read_text(encoding="utf-8"), 'model = "o3"\n')

    def test_json_invalido_no_se_toca(self):
        (self.p / ".mcp.json").write_text("{roto", encoding="utf-8")
        with self.assertRaises(connections.ConfiguracionInvalida):
            connections.conectar("claude", [str(self.p)])
        self.assertEqual((self.p / ".mcp.json").read_text(encoding="utf-8"), "{roto")

    def test_sin_uxyngraphar_o_agente_desconocido(self):
        with self.assertRaises(ValueError):
            connections.conectar("claude", [self.tmp.name])
        with self.assertRaises(ValueError):
            connections.conectar("nadie", [str(self.p)])

    def test_opencode_formato_local(self):
        connections.conectar("opencode", [str(self.p)])
        entrada = json.loads((self.p / "opencode.json").read_text())["mcp"]["uxyngraphar"]
        self.assertEqual(entrada["type"], "local")
        self.assertEqual(entrada["command"][-1], "mcp")


class PruebasMcp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = proyecto(Path(self.tmp.name) / "app")
        sub = self.p / "src" / "dentro"
        sub.mkdir(parents=True)
        parche = mock.patch.dict(os.environ, {"UXYNGRAPHAR_PROYECTO": str(sub)})
        parche.start()
        self.addCleanup(parche.stop)

    def _servir(self, *mensajes):
        salida = io.StringIO()
        mcp_server.servir(io.StringIO("\n".join(json.dumps(m) for m in mensajes) + "\n"), salida)
        return [json.loads(x) for x in salida.getvalue().splitlines()]

    def test_dialogo_completo(self):
        r = self._servir(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "sistemas_del_proyecto", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "leer_sistema", "arguments": {"id": "demo"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "leer_sistema", "arguments": {"id": "../fuera"}}},
            {"jsonrpc": "2.0", "id": 6, "method": "otra/cosa"},
        )
        self.assertEqual([x["id"] for x in r], [1, 2, 3, 4, 5, 6])
        self.assertEqual(r[0]["result"]["protocolVersion"], "2025-03-26")
        nombres = {t["name"] for t in r[1]["result"]["tools"]}
        for esperada in ("search_systems", "project_systems", "verify_integrity", "read_system",
                         "flow", "system_permissions", "project_status", "alerts", "mcp_guide",
                         "install_system", "repair_project"):
            self.assertIn(esperada, nombres)
        self.assertIn('"demo"', r[2]["result"]["content"][0]["text"])
        # Fixture mínimo sin integridad.uxyn.json: leer_sistema debe fallar (núcleo 1.7.0).
        self.assertTrue(r[3]["result"]["isError"])
        self.assertIn("SISTEMA ALTERADO", r[3]["result"]["content"][0]["text"])
        self.assertTrue(r[4]["result"]["isError"])
        self.assertEqual(r[5]["error"]["code"], -32601)

    def test_json_mal_formado(self):
        salida = io.StringIO()
        mcp_server.servir(io.StringIO("{no json\n"), salida)
        self.assertEqual(json.loads(salida.getvalue())["error"]["code"], -32700)

    def test_resumen_panel_expone_herramientas_y_comando(self):
        datos = mcp_server.resumen_panel([])
        self.assertEqual(datos["comando"], "uxyngraphar mcp")
        self.assertFalse(datos["solo_lectura"])
        self.assertTrue(datos["escritura_confirmada"])
        nombres = {h["nombre"] for h in datos["herramientas"]}
        self.assertIn("guia_mcp", nombres)
        self.assertIn("reparar_proyecto", nombres)
        self.assertTrue(any(h.get("capa") == "escritura" for h in datos["herramientas"]))
        self.assertIn("command", datos["mcp_manual"])
        self.assertIn("args", datos["mcp_manual"])
        self.assertTrue(any(a["id"] == "cursor" and a["mcp"] for a in datos["agentes"]))
        self.assertTrue(any(a["id"] == "grok" and not a["mcp"] for a in datos["agentes"]))


class TestSeccionMcpDelPanel(unittest.TestCase):
    """La sección MCP y Conectar deben verse en el menú del panel."""

    def test_mcp_esta_en_la_navegacion(self):
        from pathlib import Path
        web = Path(__file__).resolve().parents[3] / "uxyngraphar-kit-frontend"
        html = (web / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#/mcp" data-seccion="mcp" data-icono="mcp"', html)
        self.assertIn('class="nav-texto">MCP</span>', html)
        self.assertIn('href="#/conectar" data-seccion="conectar" data-icono="conectar"', html)
        self.assertLess(html.index('href="#/agentes"'), html.index('href="#/conectar"'))
        self.assertLess(html.index('href="#/conectar"'), html.index('href="#/mcp"'))
        self.assertLess(html.index('href="#/mcp"'), html.index('href="#/proyectos"'))
        app = (web / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('import * as mcp from "./views/mcp.js"', app)
        self.assertIn('import * as connect from "./views/connect.js"', app)
        self.assertIn("mcp: \"mcp\"", app)
        self.assertIn("conectar: \"conectar\"", app)
        self.assertTrue((web / "js" / "views" / "mcp.js").is_file())
        self.assertTrue((web / "js" / "views" / "connect.js").is_file())
        self.assertIn("mcp:", (web / "js" / "ui.js").read_text(encoding="utf-8"))
        self.assertIn("conectar:", (web / "js" / "ui.js").read_text(encoding="utf-8"))

    def test_texto_conectar_incluye_cli_y_verificacion(self):
        import connections
        t = connections.texto_conectar("cursor", "/tmp/demo-proyecto")
        self.assertIn("uxyngraphar conexiones conectar cursor", t["comando_cli"])
        self.assertIn("estado_proyecto", t["prompt"])
        self.assertIn("Cursor", t["nombre"])
        self.assertTrue(t["mcp_automatico"])
        grok = connections.texto_conectar("grok", "/tmp/demo-proyecto")
        self.assertFalse(grok["mcp_automatico"])
        self.assertIn("mcpServers", grok["prompt"])


if __name__ == "__main__":
    unittest.main()
