"""Tests for runtime i18n, locale parity, env aliases, security protections, and panel /api/i18n."""

from __future__ import annotations

import errno
import json
import os
import re
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import _rutas  # noqa: F401
import casa
import env_aliases
import i18n
import panel
import protecciones

PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)\}")


class TestI18nPacks(unittest.TestCase):
    def setUp(self):
        i18n.set_lang(None)
        i18n.clear_cache()

    def tearDown(self):
        i18n.set_lang(None)
        i18n.clear_cache()

    def test_supported_locales_and_exact_key_parity(self):
        langs = i18n.supported_langs()
        self.assertIn("es", langs)
        self.assertIn("en", langs)
        for domain in i18n.DOMAINS:
            es = i18n.load_domain("es", domain)
            en = i18n.load_domain("en", domain)
            self.assertTrue(es, f"empty locales/es/{domain}.json")
            self.assertEqual(set(es.keys()), set(en.keys()), f"key mismatch in {domain}.json")
            for key in es:
                es_ph = set(PLACEHOLDER_RE.findall(es[key]))
                en_ph = set(PLACEHOLDER_RE.findall(en[key]))
                self.assertEqual(es_ph, en_ph, f"placeholder mismatch in {domain}.{key}")

    def test_translation_and_strict_mode(self):
        self.assertEqual(i18n.t("nav.home", domain="panel", lang="es"), "Inicio")
        self.assertEqual(i18n.t("nav.home", domain="panel", lang="en"), "Home")
        self.assertEqual(i18n.t("nonexistent.key", domain="panel", lang="en"), "nonexistent.key")
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_I18N_STRICT": "1"}):
            with self.assertRaises(KeyError):
                i18n.t("nonexistent.key", domain="panel", lang="en")

    def test_env_lang_precedence_and_error_messages(self):
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_LANG": "en_US.UTF-8"}):
            self.assertEqual(i18n.get_lang(), "en")
            msg = casa.mensaje_de_error(FileNotFoundError(errno.ENOENT, "No such file", "foo.txt"))
            self.assertIn("does not exist", msg)
            try:
                json.loads("{bad")
            except json.JSONDecodeError as exc:
                jmsg = casa.mensaje_de_error(exc)
                self.assertIn("invalid JSON", jmsg)
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_LANG": "es"}):
            msg = casa.mensaje_de_error(FileNotFoundError(errno.ENOENT, "No such file", "foo.txt"))
            self.assertIn("no existe", msg)

    def test_env_aliases_precedence(self):
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_SIN_RED": "1"}, clear=False):
            os.environ.pop("UXYNGRAPHAR_OFFLINE", None)
            self.assertTrue(env_aliases.env_bool("UXYNGRAPHAR_OFFLINE"))
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_SIN_RED": "0", "UXYNGRAPHAR_OFFLINE": "1"}, clear=False):
            self.assertTrue(env_aliases.env_bool("UXYNGRAPHAR_OFFLINE"))

    def test_protections_deny_both_human_env_vars(self):
        rules = protecciones.reglas_deny([{"id": "demo", "permisos": {"rutas": {}, "acciones": {}}}])
        self.assertIn("Bash(UXYNGRAPHAR_HUMANO=1:*)", rules)
        self.assertIn("Bash(export UXYNGRAPHAR_HUMANO:*)", rules)
        self.assertIn("Bash(UXYNGRAPHAR_HUMAN=1:*)", rules)
        self.assertIn("Bash(export UXYNGRAPHAR_HUMAN:*)", rules)

    def test_panel_i18n_endpoint_public_and_settings_lang_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HOME": tmp}):
                srv, token = panel.crear_servidor(0, inactividad=None)
                port = srv.server_address[1]
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    # Public without cookie or X-Uxyn-Token
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/i18n?lang=en", timeout=3) as r:
                        body = json.loads(r.read())["ok"]
                    self.assertEqual(body["lang"], "en")
                    self.assertEqual(body["strings"]["nav.home"], "Home")

                    # Authenticated POST persists lang in casa.json
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/settings/lang",
                        data=json.dumps({"lang": "en"}).encode("utf-8"),
                        method="POST",
                        headers={"Content-Type": "application/json", "X-Uxyn-Token": token},
                    )
                    with urllib.request.urlopen(req, timeout=3) as r:
                        saved = json.loads(r.read())["ok"]
                    self.assertEqual(saved["lang"], "en")
                    casa_json = json.loads((Path(tmp) / "casa.json").read_text(encoding="utf-8"))
                    self.assertEqual(casa_json.get("lang"), "en")
                finally:
                    srv.shutdown()
                    srv.server_close()

    def test_installer_bilingual_build_and_cli_help_en(self):
        import subprocess
        import sys
        import uxyngraphar
        from modules.distribution.application import publish
        with tempfile.TemporaryDirectory() as tmp:
            inst = publish.construir_instalador(uxyngraphar.version(), Path(tmp))
            r_en = subprocess.run(
                [sys.executable, str(inst), "--help"],
                capture_output=True, text=True,
                env={**os.environ, "UXYNGRAPHAR_LANG": "en"},
            )
            self.assertEqual(r_en.returncode, 0)
            self.assertIn("Installs or updates the uxyngraphar tool", r_en.stdout)
            r_es = subprocess.run(
                [sys.executable, str(inst), "--help"],
                capture_output=True, text=True,
                env={**os.environ, "UXYNGRAPHAR_LANG": "es"},
            )
            self.assertEqual(r_es.returncode, 0)
            self.assertIn("Instala o actualiza la herramienta uxyngraphar", r_es.stdout)
        # CLI --lang en help
        i18n.set_lang("en")
        help_en = uxyngraphar.analizador("reparar").format_help()
        self.assertIn("Repairs the tool", help_en)
        self.assertIn("usage:", help_en)

    def test_base_scripts_accept_en_human_env_and_flags(self):
        import importlib.util
        base_dir = Path(__file__).resolve().parents[2] / "governance-systems" / "_base" / "scripts" / "uxyn"
        spec = importlib.util.spec_from_file_location("_test_uxyn_base", base_dir / "uxyn_base.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.VARIABLE_HUMAN, "UXYNGRAPHAR_HUMAN")
        with mock.patch.dict(os.environ, {"UXYNGRAPHAR_HUMAN": "1", "CI": "1"}, clear=False):
            os.environ.pop("UXYNGRAPHAR_HUMANO", None)
            self.assertTrue(mod.es_humano())
        with mock.patch.dict(os.environ, {"CI": "1"}, clear=False):
            os.environ.pop("UXYNGRAPHAR_HUMANO", None)
            os.environ.pop("UXYNGRAPHAR_HUMAN", None)
            self.assertFalse(mod.es_humano())


if __name__ == "__main__":
    unittest.main()
