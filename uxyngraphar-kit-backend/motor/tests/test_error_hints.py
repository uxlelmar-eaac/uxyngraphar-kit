"""Contrato del registro de pistas de error (`error_hints.py`): cada patrón coincide con su mensaje
real de `ejemplo`, las pistas son accionables, las docs existen y el matcher no da falsos positivos."""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
import error_hints

# Raíz de kit-backend (los `doc` de PISTAS son rutas relativas a ella); no usar `__file__` del módulo:
# la fachada puente lo resuelve a facades/device/, no al módulo canónico.
RAIZ = Path(__file__).resolve().parents[2]


class TestPistasError(unittest.TestCase):
    def test_cada_patron_coincide_con_su_ejemplo(self):
        for patron, pista, _doc, ejemplo in error_hints.HINTS:
            self.assertRegex(ejemplo, patron, f"patrón desfasado: {patron!r}")
            self.assertTrue(pista.strip(), f"pista vacía para: {patron!r}")

    def test_patrones_sin_duplicados(self):
        patrones = [p for p, *_ in error_hints.HINTS]
        self.assertEqual(len(patrones), len(set(patrones)))

    def test_docs_apuntan_a_ficheros_reales(self):
        for _patron, _pista, doc, _ejemplo in error_hints.HINTS:
            if doc:
                self.assertTrue((RAIZ / doc).is_file(), doc)

    def test_mensaje_desconocido_sin_pista(self):
        self.assertEqual(error_hints.hint_for("error que no conocemos"), ("", ""))
        self.assertEqual(error_hints.hint_for(""), ("", ""))

    def test_alias_espanol_1x(self):
        self.assertIs(error_hints.PISTAS, error_hints.HINTS)
        self.assertIs(error_hints.pista_para, error_hints.hint_for)

    def test_compuesto_apunta_al_primer_suberror(self):
        mensaje = "el sistema tiene errores:\nfichas.prueba.prefijo «PR»: exactamente 3 letras mayúsculas"
        pista, doc = error_hints.hint_for(mensaje)
        self.assertIn("3 letras", pista)
        self.assertEqual(doc, error_hints.DOC_NOMEN)

    def test_print_error_anade_pista_y_doc(self):
        import cli

        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            cli._print_error(ValueError("version: semver X.Y.Z"))
        salida = buffer.getvalue()
        self.assertIn("error: version: semver X.Y.Z", salida)
        self.assertIn("pista: ", salida)
        self.assertIn(f"más: {error_hints.DOC_ESPEC}", salida)
        self.assertNotIn("pista:", salida.split("error:")[0])

    def test_print_error_sin_pista_conocida(self):
        import cli

        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer), mock.patch("local_ai.ayuda_sin_ia", return_value=""):
            cli._print_error(ValueError("otro error cualquiera"))
        salida = buffer.getvalue()
        self.assertIn("error: otro error cualquiera", salida)
        self.assertNotIn("pista:", salida)


if __name__ == "__main__":
    unittest.main()
