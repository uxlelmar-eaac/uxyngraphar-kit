"""Presets de flujo del proyecto (.uxyngraphar/flujos/) y bloque de entrada obligatoria del agente."""

from __future__ import annotations

import json
import unittest

import _paths as _rutas  # noqa: F401
import generate
import repo
from test_projects import Entorno


class TestBloqueGobernanza(unittest.TestCase):
    def test_entrada_obligatoria_y_manual_interactivo(self):
        texto = generate.bloque([])
        self.assertIn("Entrada obligatoria", texto)
        self.assertIn("Antes de editar código del proyecto", texto)
        self.assertIn("no inventes un sistema ni codifiques a ciegas", texto.lower())
        self.assertIn("flujos/", texto)
        self.assertNotIn("No leas ni apliques", texto)
        self.assertIn("aplícalo en **cada** pedido", texto)


class TestFlujosProyecto(Entorno):
    def test_guardar_activar_listar_borrar(self):
        app = self.repo_git("app")
        repo.instalar(app, ["pruebas-demo", "pruebas-otras"], self.cat)
        self.assertEqual(
            generate.guardar_flujo(app, {**generate.leer_flujo(app), "modo": "secuencia", "secuencia": ["pruebas-demo", "pruebas-otras"]}),
            [],
        )
        fid = generate.guardar_flujo_proyecto(app, "Desarrollo")
        self.assertEqual(fid, "desarrollo")
        self.assertTrue((app / ".uxyngraphar" / "flujos" / "desarrollo.json").is_file())

        self.assertEqual(
            generate.guardar_flujo(app, {**{k: v for k, v in generate.leer_flujo(app).items() if k != "preset"},
                                        "modo": "trabajar_con", "trabajar_con": "pruebas-demo", "secuencia": []}),
            [],
        )
        self.assertIsNone(generate.leer_flujo(app).get("preset"))

        activo = generate.activar_flujo_proyecto(app, fid)
        self.assertEqual(activo["modo"], "secuencia")
        self.assertEqual(activo["secuencia"], ["pruebas-demo", "pruebas-otras"])
        self.assertEqual(activo["preset"], "desarrollo")

        lista = generate.listar_flujos_proyecto(app)
        self.assertEqual(len(lista), 1)
        self.assertTrue(lista[0]["activo"])

        generate.borrar_flujo_proyecto(app, fid)
        self.assertFalse((app / ".uxyngraphar" / "flujos" / "desarrollo.json").is_file())
        self.assertIsNone(generate.leer_flujo(app).get("preset"))

    def test_activar_exige_sistemas_instalados(self):
        app = self.repo_git("solo")
        repo.instalar(app, ["pruebas-demo"], self.cat)
        fid = generate.guardar_flujo_proyecto(app, "Solo demo")
        datos = json.loads((app / ".uxyngraphar" / "flujos" / f"{fid}.json").read_text(encoding="utf-8"))
        datos["sistemas"] = ["pruebas-demo", "pruebas-otras"]
        datos["flujo"] = {**generate.esp.FLUJO_INICIAL, "modo": "secuencia", "secuencia": ["pruebas-demo", "pruebas-otras"]}
        (app / ".uxyngraphar" / "flujos" / f"{fid}.json").write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "faltan sistemas"):
            generate.activar_flujo_proyecto(app, fid)

    def test_cli_presets(self):
        from argparse import Namespace
        from modules.cli.application.cli_commands import cmd_flujo

        app = self.repo_git("cli")
        repo.instalar(app, ["pruebas-demo"], self.cat, sistema_base="pruebas-demo")

        def args(**kw):
            base = dict(repo=str(app), accion_flujo=None, nombre_o_id=None, descripcion="",
                        modo=None, leer=None, secuencia=None, trabajar_con=None)
            base.update(kw)
            return Namespace(**base)

        self.assertEqual(cmd_flujo(args(accion_flujo="guardar-como", nombre_o_id="Base")), 0)
        self.assertEqual(cmd_flujo(args(accion_flujo="listar-presets")), 0)
        self.assertEqual(cmd_flujo(args(modo="manual")), 0)
        self.assertIsNone(generate.leer_flujo(app).get("preset"))
        self.assertEqual(cmd_flujo(args(accion_flujo="activar", nombre_o_id="base")), 0)
        self.assertEqual(generate.leer_flujo(app)["preset"], "base")
        self.assertEqual(cmd_flujo(args(accion_flujo="borrar", nombre_o_id="base")), 0)


if __name__ == "__main__":
    unittest.main()
