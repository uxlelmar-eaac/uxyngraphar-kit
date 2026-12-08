"""Casa del kit en ~/.uxyngraphar-local y sin falsos positivos de protecciones en ~."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
import core
import mcp_tools

WINDOWS = os.name == "nt"


class TestCasaLocal(unittest.TestCase):
    def test_carpeta_home_migra_legado_a_local(self):
        import arranque as ar

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            if WINDOWS:
                local = fake_home / "AppData" / "Local"
                local.mkdir(parents=True)
                legado = local / "uxyngraphar"
                esperado = "uxyngraphar-local"
            else:
                legado = fake_home / ".uxyngraphar"
                esperado = ".uxyngraphar-local"
            legado.mkdir(parents=True)
            (legado / "casa.json").write_text('{"formato": 4}\n', encoding="utf-8")
            (legado / "versiones").mkdir()
            env = {k: v for k, v in os.environ.items() if not k.startswith("UXYNGRAPHAR_")}
            env.update(
                HOME=str(fake_home),
                USERPROFILE=str(fake_home),
                LOCALAPPDATA=str(fake_home / "AppData" / "Local") if WINDOWS else env.get("LOCALAPPDATA", ""),
            )
            with mock.patch.dict(os.environ, env, clear=True):
                path = Path(ar.carpeta_home())
                self.assertEqual(path.name, esperado)
                self.assertTrue(path.is_dir())
                self.assertFalse(legado.exists())
                self.assertTrue((path / "casa.json").is_file())

    def test_project_root_ignora_casa_kit_en_home(self):
        from modules.device.application.mcp_tools_core import _is_kit_home_marker

        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            kit = fake_home / ".uxyngraphar"
            kit.mkdir(parents=True)
            (kit / "versiones").mkdir()
            (kit / "casa.json").write_text("{}\n", encoding="utf-8")
            proyecto = (fake_home / "app").resolve()
            (proyecto / ".uxyngraphar" / "sistemas-de-gobernanza").mkdir(parents=True)
            with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HOME": str(kit)}, clear=False):
                self.assertTrue(_is_kit_home_marker(kit))
                self.assertFalse(_is_kit_home_marker(proyecto / ".uxyngraphar"))
                # Desde el home (solo marca de kit): no debe devolver el home como proyecto.
                found_home = mcp_tools.raiz_proyecto(fake_home)
                self.assertTrue(found_home is None or found_home.resolve() != fake_home.resolve())
                self.assertEqual(mcp_tools.raiz_proyecto(proyecto).resolve(), proyecto)

    def test_comprobar_home_no_alerta_protecciones(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            kit = fake_home / ".uxyngraphar-local"
            kit.mkdir(parents=True)
            (kit / "versiones").mkdir()
            (kit / "casa.json").write_text("{}\n", encoding="utf-8")
            # Legado que MCP confundía con un proyecto:
            legado = fake_home / ".uxyngraphar"
            legado.mkdir()
            (legado / "versiones").mkdir()
            (legado / "casa.json").write_text("{}\n", encoding="utf-8")
            (fake_home / ".claude").mkdir()
            (fake_home / ".claude" / "settings.json").write_text(
                json.dumps({"permissions": {"deny": []}}) + "\n", encoding="utf-8"
            )
            with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HOME": str(kit)}, clear=False):
                report = core.comprobar(fake_home, alertar=False)
            self.assertEqual(report["protecciones"], "al día")


if __name__ == "__main__":
    unittest.main()
