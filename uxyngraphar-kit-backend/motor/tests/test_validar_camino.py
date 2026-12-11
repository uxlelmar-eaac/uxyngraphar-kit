"""Camino a publicar: `validar --json` con resumen por compuertas, línea «camino a publicar» y
`generar pendientes` con la compuerta «implementado» (ESPECIFICACION §2.6) en la cadena siguiente."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
from _systems import completar
import catalog
import cli
import generator


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.cat = Path(self._t.name)
        completar(catalog.crear("pruebas-demo", "Pruebas demo", "Sistema de prueba", self.cat, piezas=catalog.PIEZAS_MINIMAS))

    def tearDown(self):
        self._t.cleanup()

    def correr(self, *argv: str) -> tuple[int, str]:
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida), mock.patch.object(catalog.esp, "CATALOGO", self.cat):
            codigo = cli.main(list(argv))
        return codigo, salida.getvalue()


class TestConteoCompuertas(unittest.TestCase):
    def test_separa_estructura_de_nomenclatura(self):
        errores = ["version: semver X.Y.Z", "nomenclatura: id «x-y»: sin abreviaturas", "nomenclatura: prefijo reservado"]
        self.assertEqual(catalog.gate_counts(errores), {"estructura": 1, "nomenclatura": 2})
        self.assertEqual(catalog.gate_counts([]), {"estructura": 0, "nomenclatura": 0})
        self.assertEqual(catalog.gate_counts(["nomenclatura: solo eso"]), {"estructura": 0, "nomenclatura": 1})


class TestValidarCompuertas(Base):
    def test_json_trae_resumen_por_compuerta(self):
        codigo, texto = self.correr("validar", "pruebas-demo", "--json")
        datos = json.loads(texto)
        compuertas = datos[0]["compuertas"]
        # El fixture está completo para el desarrollo (sin errores) pero no pasa la compuerta de contenido.
        self.assertEqual(codigo, 0)
        self.assertEqual(compuertas["estructura"], {"errores": 0, "bloquea": ["instalar", "publicar"]})
        self.assertEqual(compuertas["nomenclatura"], {"errores": 0, "bloquea": ["publicar"]})
        self.assertGreater(compuertas["contenido"]["errores"], 0)
        self.assertEqual(compuertas["contenido"]["bloquea"], ["publicar"])
        self.assertNotIn("implementado", datos[0], "la evaluación completa solo se incluye con --implemented")

    def test_json_con_implemented_incluye_la_evaluacion(self):
        codigo, texto = self.correr("validar", "pruebas-demo", "--implemented", "--json")
        datos = json.loads(texto)
        self.assertEqual(codigo, 1)
        self.assertFalse(datos[0]["implementado"]["implementado"])
        self.assertEqual(datos[0]["compuertas"]["contenido"]["errores"], len(datos[0]["implementado"]["errores"]))

    def test_estructura_rota_cuenta_y_falla(self):
        manifest = json.loads((self.cat / "pruebas-demo" / "sistema.uxyn.json").read_text(encoding="utf-8"))
        manifest["version"] = "uno"
        (self.cat / "pruebas-demo" / "sistema.uxyn.json").write_text(json.dumps(manifest), encoding="utf-8")
        codigo, texto = self.correr("validar", "pruebas-demo", "--json")
        self.assertEqual(codigo, 1)
        self.assertEqual(json.loads(texto)[0]["compuertas"]["estructura"]["errores"], 1)

    def test_camino_a_publicar_con_pendientes(self):
        _codigo, texto = self.correr("validar", "pruebas-demo")
        self.assertIn("camino a publicar:", texto)
        self.assertIn("pendientes", texto)
        self.assertIn("contenido", texto)
        self.assertIn("compuerta «implementado»", texto, "el siguiente paso apunta a la compuerta que falta")

    def test_camino_listo_cuando_esta_implementado(self):
        gate = {"implementado": True, "errores": [], "avisos": [], "metricas": {}}
        with mock.patch("implementado.evaluate", return_value=gate), mock.patch("implementado.evaluar", return_value=gate):
            _codigo, texto = self.correr("validar", "pruebas-demo")
        self.assertIn("camino a publicar: listo", texto)
        self.assertIn(f"uxyngraphar publicar pruebas-demo", texto)


class TestPendientesCompuerta(Base):
    def test_incluye_compuerta_y_publicable(self):
        p = generator.pendientes("pruebas-demo", self.cat)
        self.assertTrue(p["listo"], p)                      # desarrollo completo (contrato previo intacto)
        self.assertFalse(p["publicable"])                   # pero no pasa la compuerta de contenido
        self.assertFalse(p["implementado"]["implementado"])
        self.assertTrue(p["implementado"]["errores"])
        self.assertIn("compuerta «implementado»", p["siguiente"])

    def test_compuerta_superada_avanza_a_recomendaciones(self):
        gate = {"implementado": True, "errores": [], "avisos": [], "metricas": {}}
        with mock.patch("implementado.evaluate", return_value=gate):
            p = generator.pendientes("pruebas-demo", self.cat)
        self.assertTrue(p["publicable"], p)
        self.assertNotIn("compuerta «implementado»", p["siguiente"])
        self.assertIn("recomendada", p["siguiente"], "superada la compuerta, el siguiente paso avanza")

    def test_errores_de_estructura_domina_sobre_la_compuerta(self):
        manifest = json.loads((self.cat / "pruebas-demo" / "sistema.uxyn.json").read_text(encoding="utf-8"))
        manifest["version"] = "uno"
        (self.cat / "pruebas-demo" / "sistema.uxyn.json").write_text(json.dumps(manifest), encoding="utf-8")
        p = generator.pendientes("pruebas-demo", self.cat)
        self.assertIn("Corrige:", p["siguiente"])
        self.assertFalse(p["listo"])


if __name__ == "__main__":
    unittest.main()
