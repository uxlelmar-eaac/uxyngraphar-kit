"""Servidor MCP 1.8.0: initialize, capas, lectura, escritura confirmada e integridad."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
from _systems import completar
import catalog
import mcp_tools
import mcp_server
import core
import repo

base = catalog.base


def _rpc(metodo: str, params=None, ident=1) -> dict:
    msg = {"jsonrpc": "2.0", "id": ident, "method": metodo}
    if params is not None:
        msg["params"] = params
    return mcp_server.responder(msg)


def _call(nombre: str, argumentos=None) -> dict:
    return _rpc("tools/call", {"name": nombre, "arguments": argumentos or {}})


class TestMcpServidor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        raiz = Path(self.tmp.name)
        self.casa = raiz / "casa"
        self.casa.mkdir()
        self.cat = raiz / "catalogo"
        self.cat.mkdir()
        self.app = raiz / "app"
        self.app.mkdir()
        completar(catalog.crear("mcp-demo", "Mcp demo", "Sistema MCP", self.cat))
        self.env = mock.patch.dict(os.environ, {
            "UXYNGRAPHAR_HOME": str(self.casa),
            "UXYNGRAPHAR_PROYECTO": str(self.app),
            "UXYNGRAPHAR_HUMANO": "",
        }, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)
        # Quitar HUMANO si venía del entorno real
        os.environ.pop("UXYNGRAPHAR_HUMANO", None)
        repo.instalar(self.app, ["mcp-demo"], self.cat)

    def test_initialize_y_list(self):
        r = _rpc("initialize", {"protocolVersion": "2025-06-18"})
        self.assertEqual(r["result"]["serverInfo"]["name"], "uxyngraphar")
        self.assertIn("prompts", r["result"]["capabilities"])
        tools = {t["name"] for t in _rpc("tools/list")["result"]["tools"]}
        self.assertEqual(len(tools), 39)  # 21 governance + 18 process-core
        self.assertIn("verify_integrity", tools)
        self.assertIn("read_system", tools)
        self.assertIn("alerts", tools)
        self.assertIn("mcp_guide", tools)
        self.assertIn("repair_project", tools)
        self.assertIn("read_piece", tools)
        # Opt-in legacy ES tools
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_MCP_LEGACY_TOOLS": "1"}):
            legacy_tools = {t["name"] for t in _rpc("tools/list")["result"]["tools"]}
            self.assertIn("verificar_integridad", legacy_tools)
            self.assertIn("read_system", legacy_tools)

    def test_prompts_list_y_get(self):
        lista = _rpc("prompts/list")["result"]["prompts"]
        self.assertTrue(any(p["name"] == "review_integrity" for p in lista))
        g = _rpc("prompts/get", {"name": "review_integrity"})
        self.assertIn("project_status", g["result"]["messages"][0]["content"]["text"])
        # Legacy ES prompt alias still works
        g_es = _rpc("prompts/get", {"name": "revisar_integridad"})
        self.assertIn("project_status", g_es["result"]["messages"][0]["content"]["text"])

    def test_leer_sistema_ok_e_integro(self):
        r = _call("leer_sistema", {"id": "mcp-demo"})
        self.assertFalse(r["result"]["isError"])
        self.assertIn("readme.uxyn.md", r["result"]["content"][0]["text"])

    def test_leer_sistema_bloquea_si_alterado(self):
        carpeta = repo.carpeta_instalada(self.app, "mcp-demo")
        for p in carpeta.rglob("*"):
            if p.is_file():
                try:
                    os.chmod(p, 0o644)
                except OSError:
                    pass
        (carpeta / "readme.uxyn.md").write_text("# alterado\n", encoding="utf-8")
        r = _call("leer_sistema", {"id": "mcp-demo"})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("SISTEMA ALTERADO", r["result"]["content"][0]["text"])

    def test_leer_pieza_rechaza_path_traversal(self):
        r = _call("leer_pieza", {"id": "mcp-demo", "ruta": "../fuera.md"})
        self.assertTrue(r["result"]["isError"])

    def test_leer_indice_y_guia(self):
        self.assertFalse(_call("leer_indice")["result"]["isError"])
        g = _call("guia_mcp")
        self.assertFalse(g["result"]["isError"])
        self.assertIn("confirmación", g["result"]["content"][0]["text"].lower())

    def test_escritura_exige_confirmacion(self):
        r = _call("reparar_proyecto", {})
        self.assertTrue(r["result"]["isError"])
        cuerpo = json.loads(r["result"]["content"][0]["text"])
        self.assertTrue(cuerpo["requiere_confirmacion"])
        self.assertEqual(cuerpo["frase"], "REPAIR")
        ok = _call("reparar_proyecto", {
            "confirmado_por_persona": True,
            "frase_confirmacion": "REPARAR",  # ES alias phrase still accepted
        })
        self.assertFalse(ok["result"]["isError"])

    def test_escritura_con_env_humano(self):
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HUMANO": "1"}):
            r = _call("marcar_alertas_vistas", {})
        self.assertFalse(r["result"]["isError"])

    def test_stdio_servir(self):
        entrada = io.StringIO(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n")
        salida = io.StringIO()
        self.assertEqual(mcp_server.servir(entrada, salida), 0)
        self.assertIn('"result"', salida.getvalue())

    def test_capas_en_catalogo(self):
        capas = {t["_capa"] for t in mcp_tools.HERRAMIENTAS}
        self.assertEqual(capas, {"lectura", "consulta_nucleo", "escritura"})


if __name__ == "__main__":
    unittest.main()
