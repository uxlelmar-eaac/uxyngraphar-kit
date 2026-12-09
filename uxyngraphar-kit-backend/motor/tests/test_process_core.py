"""Tests for the always-on process core (full ADR-0019 cycle)."""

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
        import linker

        data = linker.route(self.root, "planificar")
        self.assertEqual(data["destino"]["type"], "motor")
        self.assertEqual(data["destino"]["id"], "planner")

    def test_route_crear_goes_to_motor_instructions(self) -> None:
        import linker

        data = linker.route(self.root, "crear")
        self.assertEqual(data["destino"]["type"], "motor")
        self.assertEqual(data["destino"]["id"], "instructions")

    def test_route_revisar_pendientes_goes_to_inbox(self) -> None:
        import linker

        data = linker.route(self.root, "revisar-pendientes")
        self.assertEqual(data["destino"]["id"], "inbox")

    def test_unknown_act_raises(self) -> None:
        import linker

        with self.assertRaises(ValueError):
            linker.route(self.root, "no-existe")

    def test_classify_planificar(self) -> None:
        import linker

        data = linker.classify("planifica un módulo de pagos multi-sesión con varios archivos")
        self.assertEqual(data["acto"], "planificar")
        self.assertFalse(data["ambiguo"])

    def test_classify_ambiguous_opens_gate(self) -> None:
        import linker

        data = linker.classify_and_route(self.root, "xyz")
        self.assertTrue(data["requiere_clarificacion"])
        self.assertIsNone(data["ruta"])

    def test_write_map(self) -> None:
        import linker

        path = linker.write_map(self.root)
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("Mapa de vínculos", text)
        self.assertIn("`planificar`", text)

    def test_classify_common_spanish_verbs_and_security(self) -> None:
        import linker

        cases = [
            ("revisa el estado del repo", "consultar"),
            ("busca dónde está el token", "consultar"),
            ("consulta la configuración actual", "consultar"),
            ("lee el archivo de entrada", "consultar"),
            ("instala el kit en este proyecto", "adoptar"),
            ("documenta el flujo de autenticación", "mejorar-docs"),
            ("seguridad secretos", "auditar"),
        ]
        for prompt, expected in cases:
            res = linker.classify(prompt)
            self.assertEqual(res["acto"], expected, f"Failed for prompt: {prompt!r} -> {res}")
            self.assertGreaterEqual(res["confianza"], 0.65)
            self.assertFalse(res["ambiguo"], f"Unexpected ambiguity for {prompt!r}: {res}")

    def test_routes_to_installed_custom_system_and_populates_moments(self) -> None:
        import linker

        sys_dir = self.root / ".uxyngraphar" / "sistemas-de-gobernanza" / "mi-seguridad"
        sys_dir.mkdir(parents=True)
        (sys_dir / "sistema.uxyn.json").write_text(
            json.dumps({
                "manifiesto_formato": 1,
                "id": "mi-seguridad",
                "version": "1.0.0",
                "titulo": "Seguridad y secretos",
                "descripcion": "Protege secretos y credenciales.",
                "familia": "seguridad",
                "motor": ">=1.0,<2",
                "activacion": ["mi-seguridad", "mi seguridad", "seguridad secretos"],
                "enrutamiento": {"actos": ["auditar"], "momentos": ["implement", "health"]},
                "entrada": "readme.uxyn.md",
                "verificaciones": ["scripts/uxyn/verificar.py"],
            }),
            encoding="utf-8",
        )
        # 1. Explicit act routing hits the custom system instead of unrouted:ask-human
        routed = linker.route(self.root, "auditar")
        self.assertEqual(routed["destino"]["type"], "system")
        self.assertEqual(routed["destino"]["id"], "mi-seguridad")
        # 2. NL classify_and_route hits the custom system
        nl = linker.classify_and_route(self.root, "seguridad secretos")
        self.assertFalse(nl["requiere_clarificacion"])
        self.assertEqual(nl["ruta"]["destino"]["id"], "mi-seguridad")
        # 3. Capa 2 moments include the installed custom system
        md = linker.render_map_markdown(linker.build_map(self.root))
        self.assertIn("`mi-seguridad`", md)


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
        import planner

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

    def test_derive_batch_creates_ins(self) -> None:
        import planner

        created = planner.create_plan(self.root, "Batch", slug="batch")
        self._fill_plan(Path(created["ruta"]))
        planner.approve_plan(self.root, created["id"], human=True)
        batch = planner.derive_batch(self.root, created["id"])
        self.assertEqual(batch["derivar_a"], "motor:instructions")
        self.assertTrue(batch["ins_id"].startswith("INS-"))
        self.assertTrue(Path(batch["ins_ruta"]).is_file())

    def test_approve_requires_human(self) -> None:
        import planner

        created = planner.create_plan(self.root, "X", slug="x")
        with self.assertRaises(ValueError):
            planner.approve_plan(self.root, created["id"], human=False)

    def test_settings_and_index(self) -> None:
        import planner
        from modules.process.application import work_paths as wp

        planner.create_plan(self.root, "Uno", slug="uno")
        index = planner.refresh_index(self.root)
        self.assertTrue(index.is_file())
        self.assertIn("PLN-", index.read_text(encoding="utf-8"))
        settings = json.loads(wp.settings_path(self.root).read_text(encoding="utf-8"))
        self.assertIn("max_archivos_por_paso", settings)


class InstructionsClarifyCloseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _fill_ins(self, path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        for a, b in (
            ("{{resultado verificable del lote}}", "DTO listo"),
            ("{{por qué}}", "entrypoint"),
            ("{{doc o área}}", "readme"),
            ("{{qué no tocar}}", "auth"),
            ("{{sí/no observable}}", "tests verdes"),
            ("`comando exacto`", "`pytest -q`"),
        ):
            text = text.replace(a, b)
        path.write_text(text, encoding="utf-8")

    def test_instruction_lifecycle(self) -> None:
        import instructions

        created = instructions.create_instruction(self.root, "Fix login", acto="corregir", slug="login")
        self._fill_ins(Path(created["ruta"]))
        approved = instructions.approve(self.root, created["id"], human=True)
        self.assertEqual(approved["estado"], "en-curso")
        ctx = instructions.context_pack(self.root, created["id"])
        self.assertIn("R-16", ctx["instruccion"])
        closed = instructions.close(self.root, created["id"])
        self.assertEqual(closed["estado"], "hecha")

    def test_clarify_blocks_route(self) -> None:
        import clarify
        import linker

        clarify.open_question(self.root, "¿Alcance?", question="¿Solo API?")
        data = linker.classify_and_route(self.root, "arregla el bug del login")
        self.assertTrue(data["requiere_clarificacion"])
        self.assertTrue(data.get("pre_abiertas"))

    def test_verify_close_and_inbox(self) -> None:
        import instructions
        import inbox
        import close_check
        import session_state

        created = instructions.create_instruction(self.root, "Doc", acto="mejorar-docs", slug="doc")
        self._fill_ins(Path(created["ruta"]))
        instructions.approve(self.root, created["id"], human=True)
        instructions.close(self.root, created["id"])
        result = close_check.verify(self.root)
        self.assertTrue(result["ok"])
        self.assertTrue(Path(result["estado"]).is_file())
        self.assertIn("ESTADO", session_state.read_or_create(self.root))
        pending = inbox.list_pending(self.root)
        self.assertIn("total", pending)


class ToolsAreasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_her_promote_and_match(self) -> None:
        import authorized_tools as tools

        pro = tools.propose(self.root, "Smoke deploy", scope="despliegue staging smoke")
        her = tools.promote(self.root, pro["id"], human=True)
        self.assertTrue(her["id"].startswith("HER-"))
        match = tools.match_request(self.root, "usa la herramienta de despliegue smoke")
        self.assertIsNotNone(match)
        self.assertEqual(match["id"], her["id"])

    def test_areas_index(self) -> None:
        import areas

        created = areas.upsert(self.root, "Motor proceso", purpose="ciclo nativo", slug="proceso")
        self.assertTrue(created["id"].startswith("ARE-"))
        idx = areas.refresh_index(self.root)
        self.assertIn("ARE-", idx.read_text(encoding="utf-8"))


class AgentBlockTests(unittest.TestCase):
    def test_agent_block_starts_with_motor_core(self) -> None:
        import generate

        block = generate.render_agent_block([])
        self.assertIn("Núcleo motor (siempre, cada pedido)", block)
        self.assertIn("classify_request", block)
        self.assertIn("verify_close", block)
        self.assertIn("proceso/ESTADO.md", block)
        self.assertIn("no sustituye al núcleo", block)
        self.assertIn("ADR-0019", block)


class ProtectionsProcessTests(unittest.TestCase):
    def test_fixed_paths_include_proceso(self) -> None:
        import protections

        rules = protections.reglas_deny([])
        joined = "\n".join(rules)
        self.assertIn(".uxyngraphar/proceso/MAPA-DE-VINCULOS.md", joined)
        self.assertIn(".uxyngraphar/proceso/planes/**", joined)
        self.assertIn(".uxyngraphar/proceso/instrucciones/**", joined)
        self.assertIn(".uxyngraphar/proceso/ESTADO.md", joined)


class FullCycleTests(unittest.TestCase):
    def test_nl_classify_pre_plan_ins_close(self) -> None:
        import linker
        import clarify
        import planner
        import instructions
        import close_check

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)

        classified = linker.classify_and_route(root, "tal vez algo")
        self.assertTrue(classified["requiere_clarificacion"])
        pre = clarify.open_question(root, "Qué acto?", question="¿Plan o fix?")
        clarify.resolve(root, pre["id"], human=True, answer="planificar módulo pagos")

        routed = linker.classify_and_route(root, "planifica el módulo de pagos multi-sesión")
        self.assertFalse(routed["requiere_clarificacion"])
        self.assertEqual(routed["ruta"]["destino"]["id"], "planner")

        plan = planner.create_plan(root, "Pagos", slug="pagos-ciclo")
        text = Path(plan["ruta"]).read_text(encoding="utf-8")
        for a, b in (
            ("{{describir el resultado verificable del plan}}", "API pagos"),
            ("{{regla que no puede romperse durante la ejecución}}", "no auth"),
            ("{{por qué ancla el diseño}}", "contrato"),
            ("{{cambio concreto}}", "endpoint"),
            ("{{sí/no observable}}", "ok"),
            ("{{…}}", "ok"),
            ("`comando exacto`", "`true`"),
            ("`comando`", "`true`"),
            ("{{qué no tocar}}", "otros"),
        ):
            text = text.replace(a, b)
        Path(plan["ruta"]).write_text(text, encoding="utf-8")
        planner.approve_plan(root, plan["id"], human=True)
        batch = planner.derive_batch(root, plan["id"])
        ins_id = batch["ins_id"]
        instructions.approve(root, ins_id, human=True)
        instructions.close(root, ins_id)
        result = close_check.verify(root)
        self.assertTrue(result["ok"])


if __name__ == "__main__":
    unittest.main()
