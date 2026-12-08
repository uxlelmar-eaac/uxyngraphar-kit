"""Pruebas del motor: catálogo, construcción, instalación, actualización, quitar, generados y panel."""

from __future__ import annotations

import hashlib
import json
import stat
import tempfile
import threading
import unittest
import urllib.error
from unittest import mock
import urllib.request
from pathlib import Path

import _paths as _rutas  # noqa: F401
from _systems import completar, con_titulo
import catalog
import generate
import panel
import repo

base = catalog.base


def huella(carpeta: Path) -> dict[str, str]:
    return {p.relative_to(carpeta).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(carpeta.rglob("*")) if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raiz = Path(self.tmp.name)
        self.cat = raiz / "catalogo"
        self.cat.mkdir()
        self.repo = raiz / "repo"
        self.repo.mkdir()
        completar(catalog.crear("pruebas-demo", "Pruebas demo", "Sistema de prueba", self.cat))
        completar(catalog.crear("pruebas-otras", "Pruebas otras", "Segundo sistema", self.cat))

    def tearDown(self):
        repo.borrar_arbol(Path(self.tmp.name))
        self.tmp.cleanup()


class TestCatalogo(Base):
    def test_listar_y_validar(self):
        self.assertEqual([(m["id"], m["errores"]) for m in catalog.listar(self.cat)],
                         [("pruebas-demo", []), ("pruebas-otras", [])])

    def test_recien_creado_no_valida_hasta_rellenar_el_nucleo(self):
        nuevo = catalog.crear("pruebas-nuevas", "Pruebas nuevas", "", self.cat)
        errores = catalog.esp.validar_sistema(nuevo)
        self.assertTrue(any(e.startswith("sistema.uxyn.md: marcadores") for e in errores), errores)
        self.assertEqual(catalog.esp.validar_sistema(completar(nuevo)), [])

    def test_crear_parte_de_la_plantilla(self):
        demo = self.cat / "pruebas-demo"
        self.assertEqual(base.leer_manifiesto(demo)["activacion"], ["pruebas-demo", "pruebas demo"])
        self.assertIn("# Pruebas demo", (demo / base.ENTRADA).read_text(encoding="utf-8"))
        self.assertNotIn("{{", (demo / base.ENTRADA).read_text(encoding="utf-8"))
        self.assertTrue((demo / "scripts" / "uxyn" / "fichas.py").is_file())

    def test_construir_es_portatil_e_integro(self):
        salida = catalog.construir("pruebas-demo", Path(self.tmp.name) / "dist", self.cat)
        self.assertEqual(set(base.archivos_del_sistema(salida)), set(base.archivos_del_sistema(self.cat / "pruebas-demo")))
        self.assertTrue((salida / base.INTEGRIDAD).is_file())
        self.assertTrue(base.integro(base.comprobar_integridad(salida)))

    def test_editar_y_versionar(self):
        self.assertEqual(catalog.guardar_archivo("pruebas-demo", "plantillas/nueva.md", "# Guía\n", self.cat), [])
        self.assertIn("plantillas/nueva.md", catalog.archivos("pruebas-demo", self.cat))
        # 1.6.5: una carpeta propia sin declarar ya no es error en el catálogo (aviso; error solo para publicar)
        self.assertEqual(catalog.guardar_archivo("pruebas-demo", "docs/nueva.md", "# Guía\n", self.cat), [])
        self.assertEqual(catalog.versionar("pruebas-demo", "menor", self.cat), "0.2.0")
        with self.assertRaises(ValueError):
            catalog.leer_archivo("pruebas-demo", "../pruebas-otras/readme.uxyn.md", self.cat)
        malo = json.dumps({"id": "pruebas-demo"})
        self.assertTrue(catalog.guardar_archivo("pruebas-demo", base.MANIFIESTO, malo, self.cat)[0].startswith("no guardado"))
        self.assertEqual(base.leer_manifiesto(self.cat / "pruebas-demo")["version"], "0.2.0")

    def test_script_comun_cambiado_avisa_sin_fallar(self):
        fichas = "scripts/uxyn/fichas.py"
        texto = catalog.leer_archivo("pruebas-demo", fichas, self.cat) + "# cambio propio del sistema\n"
        self.assertEqual(catalog.guardar_archivo("pruebas-demo", fichas, texto, self.cat), [])
        (demo,) = [m for m in catalog.listar(self.cat) if m["id"] == "pruebas-demo"]
        self.assertEqual(demo["errores"], [])
        self.assertTrue(any(a.startswith(f"{fichas}: difiere de sistemas-de-gobernanza/_base") for a in demo["avisos"]), demo["avisos"])
        construido = catalog.construir("pruebas-demo", Path(self.tmp.name) / "dist-comun", self.cat)
        self.assertNotIn("cambio propio", (construido / fichas).read_text(encoding="utf-8"), "construir usa la de _base (M-06)")
        catalog.construir("pruebas-demo", Path(self.tmp.name) / "dist", self.cat)


class TestRepo(Base):
    def test_instalar_genera_indice_agentes_y_flujo(self):
        (self.repo / "AGENTES.md").write_text("# Mis reglas\n\nNo tocar.\n", encoding="utf-8")
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        sistema = self.repo / ".uxyngraphar" / "sistemas-de-gobernanza" / "pruebas-demo"
        self.assertTrue((sistema / base.INTEGRIDAD).is_file())
        # bits de permiso y no os.access: como root os.access dice que todo se puede escribir (C-01)
        self.assertEqual(stat.S_IMODE((sistema / "readme.uxyn.md").stat().st_mode) & 0o222, 0)
        self.assertTrue((self.repo / ".uxyngraphar" / "trabajo" / "pruebas-demo").is_dir())
        self.assertIn("`pruebas-demo`", (self.repo / ".uxyngraphar" / "indice.uxyn.md").read_text(encoding="utf-8"))
        agentes = (self.repo / "AGENTES.md").read_text(encoding="utf-8")
        self.assertTrue(agentes.startswith("# Mis reglas\n\nNo tocar.\n"))
        self.assertEqual(agentes.count(generate.INICIO), 1)
        self.assertTrue((self.repo / "AGENTS.md").is_file())
        self.assertEqual(generate.leer_flujo(self.repo)["modo"], "manual")
        repo.instalar(self.repo, ["pruebas-otras"], self.cat)
        self.assertEqual((self.repo / "AGENTES.md").read_text(encoding="utf-8").count(generate.INICIO), 1)

    def test_actualizar_no_toca_el_trabajo(self):
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        trabajo = self.repo / ".uxyngraphar" / "trabajo" / "pruebas-demo"
        (trabajo / "fichas").mkdir()
        (trabajo / "fichas" / "mia.md").write_text("---\nid: x\nstatus: abierta\n---\n", encoding="utf-8")
        (trabajo / "ajustes.uxyn.json").write_text('{"limite": 3}', encoding="utf-8")
        antes = huella(self.repo / ".uxyngraphar" / "trabajo")
        self.assertEqual(repo.actualizar(self.repo, None, self.cat), [])
        catalog.guardar_archivo("pruebas-demo", "readme.uxyn.md", con_titulo(self.cat / "pruebas-demo", "Demo v2"), self.cat)
        catalog.versionar("pruebas-demo", "menor", self.cat)
        self.assertTrue(repo.estado(self.repo, self.cat)[0]["actualizable"])
        self.assertEqual(repo.actualizar(self.repo, None, self.cat), ["pruebas-demo"])
        self.assertEqual(base.leer_manifiesto(self.repo / ".uxyngraphar" / "sistemas-de-gobernanza" / "pruebas-demo")["version"], "0.2.0")
        self.assertEqual(huella(self.repo / ".uxyngraphar" / "trabajo"), antes)

    def test_alterado_se_detecta_y_se_repara(self):
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        reglas = self.repo / ".uxyngraphar" / "sistemas-de-gobernanza" / "pruebas-demo" / "readme.uxyn.md"
        reglas.chmod(0o644)
        reglas.write_text("# hackeado\n", encoding="utf-8")
        self.assertFalse(repo.estado(self.repo, self.cat)[0]["integro"])
        self.assertEqual(repo.actualizar(self.repo, ["pruebas-demo"], self.cat), ["pruebas-demo"])
        self.assertTrue(repo.estado(self.repo, self.cat)[0]["integro"])

    def test_quitar_conserva_trabajo_y_limpia_flujo(self):
        repo.instalar(self.repo, ["pruebas-demo", "pruebas-otras"], self.cat)
        self.assertEqual(generate.guardar_flujo(self.repo, {**generate.leer_flujo(self.repo), "modo": "trabajar_con", "trabajar_con": "pruebas-demo"}), [])
        repo.quitar(self.repo, "pruebas-demo")
        self.assertFalse((self.repo / ".uxyngraphar" / "sistemas-de-gobernanza" / "pruebas-demo").exists())
        self.assertTrue((self.repo / ".uxyngraphar" / "trabajo" / "pruebas-demo").is_dir())
        flujo = generate.leer_flujo(self.repo)
        self.assertEqual((flujo["modo"], flujo["trabajar_con"]), ("manual", None))
        repo.quitar(self.repo, "pruebas-otras", con_trabajo=True)
        self.assertFalse((self.repo / ".uxyngraphar" / "trabajo" / "pruebas-otras").exists())

    def test_flujo_humano_no_se_sobrescribe(self):
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        self.assertEqual(generate.guardar_flujo(self.repo, {**generate.leer_flujo(self.repo), "modo": "secuencia", "secuencia": ["pruebas-demo"]}), [])
        repo.instalar(self.repo, ["pruebas-otras"], self.cat)
        self.assertEqual(generate.leer_flujo(self.repo)["modo"], "secuencia")
        self.assertTrue(generate.guardar_flujo(self.repo, {**generate.leer_flujo(self.repo), "secuencia": ["noexiste"]}))

    def test_sistema_base_al_instalar(self):
        with self.assertRaises(ValueError):
            repo.instalar(self.repo, ["pruebas-demo"], self.cat, sistema_base="pruebas-otras")
        repo.instalar(self.repo, ["pruebas-otras"], self.cat, sistema_base="pruebas-otras")
        flujo = generate.leer_flujo(self.repo)
        self.assertEqual((flujo["modo"], flujo["trabajar_con"]), ("trabajar_con", "pruebas-otras"))
        self.assertIn("se aplica en cada pedido", (self.repo / "AGENTES.md").read_text(encoding="utf-8"))

    def test_protecciones_siguen_a_los_sistemas(self):
        ajustes = self.repo / ".claude" / "settings.json"
        ajustes.parent.mkdir()
        ajustes.write_text(json.dumps({"permissions": {"deny": ["Read(.env)"]}}), encoding="utf-8")
        m = base.leer_manifiesto(self.cat / "pruebas-demo")
        m["permisos"]["rutas"] = {"protegidas": ["reglas/**"], "fuera_de_ia": ["archivo/"]}
        self.assertEqual(catalog.guardar_archivo("pruebas-demo", "sistema.uxyn.json", json.dumps(m), self.cat), [])
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        deny = json.loads(ajustes.read_text(encoding="utf-8"))["permissions"]["deny"]
        for regla in ("Read(.env)", "Edit(.uxyngraphar/sistemas-de-gobernanza/**)", "Write(.uxyngraphar/flujo.uxyn.json)",
                      "Write(.uxyngraphar/flujos/**)",
                      "Edit(.uxyngraphar/trabajo/pruebas-demo/reglas/**)", "Bash(UXYNGRAPHAR_HUMANO=1:*)"):
            self.assertIn(regla, deny)
        self.assertNotIn("Edit(.uxyngraphar/trabajo/*/ajustes.uxyn.json)", deny)
        self.assertNotIn("Write(.uxyngraphar/trabajo/*/ajustes.uxyn.json)", deny)
        self.assertIn(".uxyngraphar/trabajo/pruebas-demo/archivo/", (self.repo / ".cursorignore").read_text(encoding="utf-8"))
        repo.instalar(self.repo, ["pruebas-otras"], self.cat)
        self.assertEqual(json.loads(ajustes.read_text(encoding="utf-8"))["permissions"]["deny"], deny)
        repo.quitar(self.repo, "pruebas-demo")
        repo.quitar(self.repo, "pruebas-otras")
        deny_final = json.loads(ajustes.read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertIn("Read(.env)", deny_final)
        self.assertNotIn("Edit(.uxyngraphar/trabajo/pruebas-demo/reglas/**)", deny_final)
        self.assertIn("Edit(.uxyngraphar/sistemas-de-gobernanza/**)", deny_final,
                      "el núcleo proceso/ sigue protegido aunque no queden sistemas de catálogo")
        self.assertFalse((self.repo / ".cursorignore").exists())

    def test_catalogo_completo_no_instala_ci(self):
        ids = [m["id"] for m in catalog.listar(self.cat)]
        repo.instalar(self.repo, ids, self.cat)
        repo.actualizar(self.repo, None, self.cat, forzar=True)
        ci = (".github", ".gitlab-ci.yml", ".circleci", "bitbucket-pipelines.yml", "azure-pipelines.yml", ".woodpecker",
              ".forgejo", ".gitea", "Jenkinsfile", ".travis.yml", ".buildkite")
        self.assertEqual([n for n in ci if (self.repo / n).exists()], [])
        for sistema in (self.repo / ".uxyngraphar" / "sistemas-de-gobernanza").iterdir():
            for p in sistema.rglob("*"):
                self.assertNotIn("workflows", p.parts, p)
                if p.suffix in (".yml", ".yaml"):
                    self.assertNotIn("runs-on:", p.read_text(encoding="utf-8"), p)

    def test_verificar_ejecuta_scripts(self):
        repo.instalar(self.repo, ["pruebas-demo"], self.cat)
        r = repo.verificar(self.repo)
        self.assertEqual([(x["sistema"], x["codigo"]) for x in r], [("pruebas-demo", 0)])


class TestLanzador(unittest.TestCase):
    def test_version_con_id_sube_la_del_sistema(self):
        import uxyngraphar
        with mock.patch.object(uxyngraphar.cli, "main", return_value=0) as catalogo_main, \
                mock.patch.object(uxyngraphar, "cmd_version", return_value=0) as herramienta:
            uxyngraphar.main(["version", "pruebas-demo", "menor"])
            catalogo_main.assert_called_once_with(["version", "pruebas-demo", "minor"])
            uxyngraphar.main(["version"])
            herramienta.assert_called_once()


class TestPanel(unittest.TestCase):
    def test_api_exige_token(self):
        servidor, token = panel.crear_servidor(0)
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        url = f"http://127.0.0.1:{servidor.server_address[1]}"
        try:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(url + "/api/catalogo")
            ctx.exception.close()   # la respuesta de error también es un archivo abierto (ResourceWarning en 3.15)
            self.assertEqual(ctx.exception.code, 403)
            pedido = urllib.request.Request(url + "/api/catalogo", headers={"X-Uxyn-Token": token})
            with urllib.request.urlopen(pedido) as r:
                self.assertIsInstance(json.loads(r.read())["ok"], list)
            with urllib.request.urlopen(url + "/") as r:
                self.assertIn(b"uxyngraphar", r.read())
        finally:
            servidor.shutdown()
            servidor.server_close()
            hilo.join(5)


if __name__ == "__main__":
    unittest.main()
