"""Núcleo inmutable: recibo externo, comprobar, alertas."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _rutas  # noqa: F401
from _sistemas import completar
import catalogo
import nucleo
import repo

base = catalogo.base


class TestNucleo(unittest.TestCase):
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
        completar(catalogo.crear("demo-nuc", "Demo nuc", "Prueba de recibo", self.cat))
        self.env = mock.patch.dict(os.environ, {"UXYNGRAPHAR_HOME": str(self.casa)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_instalar_escribe_recibo_y_comprobar_ok(self):
        repo.instalar(self.app, ["demo-nuc"], self.cat)
        m = base.leer_manifiesto(repo.carpeta_instalada(self.app, "demo-nuc"))
        recibo = nucleo.leer_recibo(self.app, "uxyngraphar", m["id"], m["version"])
        self.assertIsNotNone(recibo)
        self.assertEqual(recibo["sha256_integridad"], nucleo._sha_integridad(repo.carpeta_instalada(self.app, "demo-nuc")))
        inf = nucleo.comprobar(self.app, alertar=False)
        self.assertTrue(inf["ok"])
        self.assertTrue(inf["sistemas"][0]["integro"])
        self.assertFalse(inf["sistemas"][0]["sin_recibo"])

    def test_archivo_alterado_falla(self):
        repo.instalar(self.app, ["demo-nuc"], self.cat)
        carpeta = repo.carpeta_instalada(self.app, "demo-nuc")
        os.chmod(carpeta / "readme.uxyn.md", 0o644)
        (carpeta / "readme.uxyn.md").write_text("# tocado\n", encoding="utf-8")
        inf = nucleo.comprobar(self.app, "demo-nuc", alertar=True)
        self.assertFalse(inf["sistemas"][0]["integro"])
        self.assertTrue(any(a["tipo"] == "integridad" for a in nucleo.alertas()))

    def test_integridad_reescrita_a_juego_falla_por_recibo(self):
        repo.instalar(self.app, ["demo-nuc"], self.cat)
        carpeta = repo.carpeta_instalada(self.app, "demo-nuc")
        for p in carpeta.rglob("*"):
            if p.is_file():
                try:
                    os.chmod(p, 0o644)
                except OSError:
                    pass
        (carpeta / "readme.uxyn.md").write_text("# tocado a juego\n", encoding="utf-8")
        (carpeta / base.INTEGRIDAD).write_text(
            json.dumps(base.calcular_integridad(carpeta), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        # Sin el recibo, comprobar_integridad pasaría; con recibo debe fallar.
        self.assertTrue(base.integro(base.comprobar_integridad(carpeta)))
        inf = nucleo.comprobar(self.app, "demo-nuc", alertar=False)
        self.assertTrue(inf["sistemas"][0]["recibo_roto"])
        self.assertFalse(inf["sistemas"][0]["integro"])

    def test_asegurar_recibos_backfill(self):
        repo.instalar(self.app, ["demo-nuc"], self.cat)
        m = base.leer_manifiesto(repo.carpeta_instalada(self.app, "demo-nuc"))
        ruta = nucleo.ruta_recibo(self.app, "uxyngraphar", m["id"], m["version"])
        ruta.unlink()
        hechos = nucleo.asegurar_recibos(self.app)
        self.assertEqual(hechos, ["demo-nuc"])
        self.assertTrue(ruta.is_file())

    def test_cmd_estado_sale_distinto_de_cero_si_alterado(self):
        from types import SimpleNamespace
        from modules.cli.application.cli_commands import cmd_estado
        repo.instalar(self.app, ["demo-nuc"], self.cat)
        self.assertEqual(cmd_estado(SimpleNamespace(repo=str(self.app))), 0)
        carpeta = repo.carpeta_instalada(self.app, "demo-nuc")
        os.chmod(carpeta / "readme.uxyn.md", 0o644)
        (carpeta / "readme.uxyn.md").write_text("# tocado\n", encoding="utf-8")
        self.assertEqual(cmd_estado(SimpleNamespace(repo=str(self.app))), 1)


if __name__ == "__main__":
    unittest.main()
