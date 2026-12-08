"""Fallos vistos usando la 1.5.16 como una persona normal (contenedor limpio, Python 3.10): cada prueba los reproduce."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _paths as _rutas  # noqa: F401
import catalog
import cli
import uninstall
import naming
import uxyngraphar
from test_informe_qa_1_5_15 import SinCatalogoElegido, salida, sistema_de_autor

base = catalog.base


class TestCrearConPrimeraPalabraCorta(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.cat = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_prefijo_de_ids_con_primera_palabra_corta(self):
        self.assertEqual(naming.proponer_prefijo("mi-sistema", set()), "MIS")
        self.assertEqual(naming.proponer_prefijo("ux-ab", set()), "UXA")
        # Lo que ya funcionaba no cambia de prefijo.
        self.assertEqual(naming.proponer_prefijo("contratos-de-pago", set()), "CON")
        self.assertEqual(naming.proponer_prefijo("revision-de-pagos", set()), "REV")

    def test_crear_mi_sistema(self):
        c = catalog.crear("mi-sistema", "Mi sistema", "", self.cat, familia="proceso")
        m = json.loads((c / base.MANIFIESTO).read_text(encoding="utf-8"))
        self.assertTrue(all(naming.PREFIJO.match(f["prefijo"]) for f in m["fichas"].values()), m["fichas"])

    def test_crear_que_falla_no_deja_restos(self):
        with mock.patch.object(catalog, "_agregar_pieza", side_effect=ValueError("falla a propósito")), \
                self.assertRaises(ValueError):
            catalog.crear("mi-sistema", "Mi sistema", "", self.cat)
        self.assertFalse((self.cat / "mi-sistema").exists(), "no queda una carpeta a medias")
        catalog.crear("mi-sistema", "Mi sistema", "", self.cat)   # y reintentar ya no dice «ya existe»


class TestMensajesVacios(SinCatalogoElegido):
    def test_nomenclatura_sin_pendientes_lo_dice(self):
        codigo, out, _ = salida(cli.main, ["nomenclatura"])
        self.assertEqual(codigo, 0)
        self.assertIn("Nada pendiente", out)

    def test_deshacer_lista_sin_respaldos_lo_dice(self):
        proyecto = self.t / "proyecto"
        (proyecto / ".git").mkdir(parents=True)
        codigo, out, _ = salida(cli.main, ["deshacer", "--repo", str(proyecto), "--lista"])
        self.assertEqual(codigo, 0)
        self.assertIn("No hay cambios que deshacer", out)

    def test_desinstalar_con_un_sistema_en_singular(self):
        sistema_de_autor(self.home / "catalogo", "mio")
        codigo, _, err = salida(uxyngraphar.main, ["desinstalar", "--alcance", "herramienta", "--si"])
        self.assertEqual(codigo, 2)
        self.assertIn("se borraría 1 sistema que escribiste", err)
        with self.assertRaisesRegex(uninstall.CatalogoSinConfirmar, "se borraría 1 sistema que"):
            uninstall.ejecutar("herramienta")
        sistema_de_autor(self.home / "catalogo", "otro")
        self.assertIn("se borrarían 2 sistemas que escribiste", salida(uxyngraphar.main, ["desinstalar", "--alcance", "herramienta", "--si"])[2])


class TestOpcionesDeSubcomandos(unittest.TestCase):
    def test_buscar_familia_inexistente(self):
        codigo, out, err = salida(cli.main, ["buscar", "--familia", "nada"])
        self.assertEqual(codigo, 2)
        self.assertEqual(out, "")
        # Wire EN: Spanish argv normalizes to search/--family; argparse wording varies by Python.
        self.assertRegex(err, r"uxyngraphar (buscar|search): error: (argument )?(--familia|--family)")
        for familia in naming.NORMA["familias"]:
            self.assertIn(familia, err)

    def test_opcion_desconocida_da_el_uso_del_subcomando(self):
        cases = (
            (["buscar", "--nada"], ("uxyngraphar buscar", "uxyngraphar search")),
            (["estado", "--zzz"], ("uxyngraphar estado", "uxyngraphar status")),
            (["creador", "modelos", "--x"], ("uxyngraphar creador modelos", "uxyngraphar creator models")),
            (["catalogo", "extra"], ("uxyngraphar catalogo", "uxyngraphar catalog")),
        )
        for args, progs in cases:
            codigo, out, err = salida(cli.main, args)
            self.assertEqual(codigo, 2, args)
            self.assertEqual(out, "", args)
            self.assertTrue(any(f"uso: {prog} [-h]" in err for prog in progs) or any(f"uso: {prog.split()[0]} {prog.split()[1]} [-h]" in err for prog in progs if len(prog.split())>=2), err)
            self.assertTrue(any(f"{prog}: error:" in err for prog in progs) or "creator: error:" in err or "creador: error:" in err, err)
            self.assertIn(args[-1], err, args)
            self.assertTrue(any(f"{prog} --help" in err for prog in progs) or "creator --help" in err or "creador --help" in err, err)
            self.assertNotIn("COMANDO ...", err, args)

    def test_por_el_lanzador_tambien(self):
        codigo, _, err = salida(uxyngraphar.main, ["buscar", "--nada"])
        self.assertEqual(codigo, 2)
        self.assertTrue(
            "uxyngraphar buscar: error: opción desconocida: --nada" in err
            or "uxyngraphar search: error: opción desconocida: --nada" in err,
            err,
        )


if __name__ == "__main__":
    unittest.main()
