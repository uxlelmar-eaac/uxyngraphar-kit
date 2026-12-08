"""Tests for the always-on process core (linker + planner)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MOTOR), str(MOTOR / "facades" / "process"), str(MOTOR / "facades" / "catalog")]


class LinkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / ".uxyngraphar" / "sistemas-de-gobernanza").mkdir(parents=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_route_planificar_goes_to_motor_planner(self) -> None:
        import vinculador as linker

        data = linker.route(self.root, "planificar")
        self.assertEqual(data["destino"]["type"], "motor")
        self.assertEqual(data["destino"]["id"], "planner")

    def test_route_crear_without_system_falls_back_to_planner(self) -> None:
        import vinculador as linker

        data = linker.route(self.root, "crear")
        self.assertTrue(data["fallback_usado"])
        self.assertEqual(data["destino"]["type"], "motor")

    def test_route_crear_with_installed_system(self) -> None:
        import vinculador as linker

        sid = "instrucciones-aprobadas"
        folder = self.root / ".uxyngraphar" / "sistemas-de-gobernanza" / sid
        folder.mkdir(parents=True)
        (folder / "sistema.uxyn.json").write_text(
            json.dumps({
                "manifiesto_formato": 1,
                "id": sid,
                "version": "1.0.0",
                "titulo": "Instrucciones",
                "descripcion": "x",
                "familia": "proceso",
                "motor": ">=1.0,<2",
                "entrada": "readme.uxyn.md",
                "verificaciones": [],
                "alcance": {"problemas": [{"id": "p", "descripcion": "d"}], "fuera_de_alcance": [
                    {"tema": "a", "derivar_a": None}, {"tema": "b", "derivar_a": None}
                ]},
                "activacion": [sid],
            }),
            encoding="utf-8",
        )
        data = linker.route(self.root, "crear")
        self.assertFalse(data["fallback_usado"])
        self.assertEqual(data["destino"]["id"], sid)

    def test_unknown_act_raises(self) -> None:
        import vinculador as linker

        with self.assertRaises(ValueError):
            linker.route(self.root, "no-existe")

    def test_write_map(self) -> None:
        import vinculador as linker

        path = linker.write_map(self.root)
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("Mapa de vínculos", text)
        self.assertIn("`planificar`", text)


class PlannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _fill_plan(self, path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        text = text.replace("{{describir el resultado verificable del plan}}", "Entregar endpoint X")
        text = text.replace("{{regla que no puede romperse durante la ejecución}}", "No tocar auth")
        text = text.replace("{{por qué ancla el diseño}}", "contrato actual")
        text = text.replace("{{cambio concreto}}", "añadir DTO")
        text = text.replace("{{sí/no observable}}", "compila")
        text = text.replace("{{…}}", "ok")
        text = text.replace("`comando exacto`", "`pytest -q`")
        text = text.replace("`comando`", "`pytest -q`")
        text = text.replace("{{qué no tocar}}", "otros módulos")
        path.write_text(text, encoding="utf-8")

    def test_create_approve_next_advance(self) -> None:
        import planificador as planner

        created = planner.create_plan(self.root, "Módulo pagos", slug="pagos")
        self.assertTrue(created["id"].startswith("PLN-"))
        path = Path(created["ruta"])
        self._fill_plan(path)
        approved = planner.approve_plan(self.root, created["id"], human=True)
        self.assertEqual(approved["estado"], "en-curso")
        self.assertEqual(approved["paso_actual"], "1.1")
        packet = planner.next_step(self.root, created["id"])
        self.assertIn("1.1", packet["paso_actual"])
        self.assertIn("### 1.1", packet["paquete"])
        advanced = planner.advance(self.root, created["id"])
        self.assertEqual(advanced["paso_actual"], "1.2")
        done = planner.advance(self.root, created["id"])
        self.assertTrue(done["cerrado"])
        self.assertEqual(done["estado"], "hecha")

    def test_approve_requires_human(self) -> None:
        import planificador as planner

        created = planner.create_plan(self.root, "X", slug="x")
        with self.assertRaises(ValueError):
            planner.approve_plan(self.root, created["id"], human=False)

    def test_settings_and_index(self) -> None:
        import planificador as planner
        from modules.process.application import work_paths as wp

        planner.create_plan(self.root, "Uno", slug="uno")
        index = planner.refresh_index(self.root)
        self.assertTrue(index.is_file())
        self.assertIn("PLN-", index.read_text(encoding="utf-8"))
        settings = json.loads(wp.settings_path(self.root).read_text(encoding="utf-8"))
        self.assertIn("max_archivos_por_paso", settings)


class AgentBlockTests(unittest.TestCase):
    def test_agent_block_starts_with_motor_core(self) -> None:
        import generate

        block = generate.render_agent_block([])
        self.assertIn("Núcleo motor (siempre, cada pedido)", block)
        self.assertIn("route_act", block)
        self.assertIn("proceso/MAPA-DE-VINCULOS.md", block)
        self.assertIn("no sustituye al núcleo", block)


class ProtectionsProcessTests(unittest.TestCase):
    def test_fixed_paths_include_proceso(self) -> None:
        import protecciones

        rules = protecciones.reglas_deny([])
        joined = "\n".join(rules)
        self.assertIn(".uxyngraphar/proceso/MAPA-DE-VINCULOS.md", joined)
        self.assertIn(".uxyngraphar/proceso/planes/**", joined)


if __name__ == "__main__":
    unittest.main()
