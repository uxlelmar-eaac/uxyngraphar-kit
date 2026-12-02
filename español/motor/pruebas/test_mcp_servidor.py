"""Servidor MCP: initialize, herramientas e integridad que bloquea leer_sistema."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _rutas  # noqa: F401
from _sistemas import completar
import catalogo
import mcp_servidor
import nucleo
import repo

base = catalogo.base


def _rpc(metodo: str, params=None, ident=1) -> dict:
    msg = {"jsonrpc": "2.0", "id": ident, "method": metodo}
    if params is not None:
        msg["params"] = params
    return mcp_servidor.responder(msg)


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
        completar(catalogo.crear("mcp-demo", "Mcp demo", "Sistema MCP", self.cat))
        self.env = mock.patch.dict(os.environ, {
            "UXYNGRAPHAR_HOME": str(self.casa),
            "UXYNGRAPHAR_PROYECTO": str(self.app),
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        repo.instalar(self.app, ["mcp-demo"], self.cat)

    def test_initialize_y_list(self):
        r = _rpc("initialize", {"protocolVersion": "2025-06-18"})
        self.assertEqual(r["result"]["serverInfo"]["name"], "uxyngraphar")
        tools = {t["name"] for t in _rpc("tools/list")["result"]["tools"]}
        self.assertIn("verificar_integridad", tools)
        self.assertIn("leer_sistema", tools)
        self.assertIn("alertas", tools)

    def test_leer_sistema_ok_e_integro(self):
        r = _rpc("tools/call", {"name": "leer_sistema", "arguments": {"id": "mcp-demo"}})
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
        r = _rpc("tools/call", {"name": "leer_sistema", "arguments": {"id": "mcp-demo"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("SISTEMA ALTERADO", r["result"]["content"][0]["text"])

    def test_stdio_servir(self):
        entrada = io.StringIO(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n")
        salida = io.StringIO()
        self.assertEqual(mcp_servidor.servir(entrada, salida), 0)
        self.assertIn('"result"', salida.getvalue())


if __name__ == "__main__":
    unittest.main()
