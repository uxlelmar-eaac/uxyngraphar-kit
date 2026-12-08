"""Pruebas del núcleo visual del panel: todo color y toda tipografía de `web/` salen de los 20 primitivos y de los
tokens de fuente, con los mismos valores que `src/common/styles/globals.css` del frontend y la landing."""

from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

import _paths as _rutas  # noqa: F401

WEB = Path(__file__).resolve().parents[3] / "uxyngraphar-kit-frontend"
ESTILOS = WEB / "styles.css"

PRIMITIVOS = {
    "--color-ink": "#121002", "--color-depth": "#0b0a01", "--color-brand": "#b8a018", "--color-brand-alt": "#a6a07e",
    "--color-tone": "#e84800", "--color-canvas": "#fbfaf3", "--color-surface": "#f6f4e3", "--color-edge": "#fefdfa",
    "--color-affirm": "#00a870", "--color-signal": "#cc1600",
    "--color-on-ink": "#fefdfa", "--color-on-depth": "#fefdfa", "--color-on-brand": "#121002", "--color-on-brand-alt": "#121002",
    "--color-on-tone": "#121002", "--color-on-canvas": "#121002", "--color-on-surface": "#121002", "--color-on-edge": "#121002",
    "--color-on-affirm": "#121002", "--color-on-signal": "#fefdfa",
}
FAMILIAS = {"--font-heading": "'Poppins'", "--font-body": "'Inter'", "--font-accent": "'Montserrat'"}
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
DECLARACION = re.compile(r"(--[a-z0-9-]+)\s*:\s*([^;]+);")


def expandir(hex_: str) -> str:
    h = hex_.lower()
    return "#" + "".join(c * 2 for c in h[1:]) if len(h) == 4 else h


def sin_comentarios(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


class EstilosDelPanel(unittest.TestCase):
    def setUp(self):
        # styles.css y las hojas de cada sección (flows.css…): todas siguen las mismas reglas
        hojas = [ESTILOS] + sorted(p for p in WEB.glob("*.css") if p != ESTILOS)
        self.css = sin_comentarios("\n".join(p.read_text(encoding="utf-8") for p in hojas))
        self.tokens = dict(DECLARACION.findall(self.css))

    def test_los_primitivos_coinciden_con_los_de_las_apps(self):
        for clave, valor in PRIMITIVOS.items():
            self.assertEqual(self.tokens.get(clave, "").strip().lower(), valor, clave)

    def test_solo_los_primitivos_escriben_hex(self):
        fugas = [linea.strip() for linea in self.css.splitlines()
                 if HEX.search(linea) and not re.match(r"\s*--color-(on-)?[a-z-]+\s*:\s*#[0-9a-fA-F]{6};\s*$", linea)]
        self.assertEqual(fugas, [])

    def test_no_hay_colores_por_funcion_ni_por_nombre(self):
        fugas = re.findall(r"\b(?:rgba?|hsla?|hwb|oklch|oklab)\(|:\s*(?:white|black)\b", self.css)
        self.assertEqual(fugas, [])

    def test_la_tipografia_sale_de_los_tokens(self):
        for clave, familia in FAMILIAS.items():
            self.assertTrue(self.tokens.get(clave, "").startswith(familia), clave)
        reglas = re.sub(r"@font-face\s*\{[^}]*\}", "", self.css)   # sus descriptores declaran la fuente, no la aplican
        fugas = []
        for prop, valor in re.findall(r"(?<![-\w])(font-family|font-size|font-weight|line-height|font)\s*:\s*([^;}]+)", reglas):
            if valor.strip() != "inherit" and not re.fullmatch(r"var\(--(font|line-height)-[a-z0-9-]+\)", valor.strip()):
                fugas.append(f"{prop}: {valor.strip()}")
        self.assertEqual(fugas, [])

    def test_las_fuentes_estan_empaquetadas_con_su_licencia(self):
        for url in re.findall(r"url\('([^']+)'\)", self.css):
            self.assertTrue((WEB / url).is_file(), url)
        for familia in ("inter", "poppins", "montserrat"):
            self.assertTrue((WEB / "fonts" / f"OFL-{familia}.txt").is_file(), familia)

    def test_el_icono_es_la_marca_oficial_png(self):
        """El panel y los accesos usan la PNG oficial (Logo-uxyngraphar), no un SVG inventado."""
        icono = WEB / "icono.png"
        self.assertTrue(icono.is_file(), "falta web/icono.png")
        self.assertEqual(icono.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertFalse((WEB / "icono.svg").exists(), "no debe quedar un icono.svg inventado")

    def test_js_del_panel_pasa_node_check(self):
        """Un SyntaxError en cualquier módulo deja el panel en blanco (menú sí, contenido no)."""
        if not shutil.which("node"):
            self.skipTest("sin node")
        malos = []
        for ruta in sorted((WEB / "js").rglob("*.js")):
            r = subprocess.run(["node", "--check", str(ruta)], capture_output=True, text=True)
            if r.returncode:
                malos.append(f"{ruta.relative_to(WEB)}: {(r.stderr or r.stdout).strip().splitlines()[-1]}")
        self.assertEqual(malos, [], "JS inválido:\n" + "\n".join(malos))

    def test_js_del_panel_enlaza_modulos_es(self):
        """Un export faltante rompe el grafo ES de app.js y deja todas las secciones en blanco."""
        import_re = re.compile(r"(?:import|export)\s*\{([^}]+)\}\s*from\s*['\"](\.[^'\"]+)['\"]")
        decl_re = re.compile(r"export\s+(?:async\s+)?(?:function\*?|const|let|var|class)\s+([A-Za-z0-9_$]+)")
        list_re = re.compile(r"export\s*\{([^}]+)\}(?!\s*from)")
        reexport_re = re.compile(r"export\s*\{([^}]+)\}\s*from\s*['\"][^'\"]+['\"]")

        exports_por_archivo: dict[Path, set[str]] = {}
        archivos = sorted((WEB / "js").rglob("*.js"))
        for ruta in archivos:
            src = ruta.read_text(encoding="utf-8")
            ex = set(decl_re.findall(src))
            for bloque in list_re.findall(src) + reexport_re.findall(src):
                for parte in bloque.split(","):
                    limpio = parte.strip()
                    if not limpio:
                        continue
                    ex.add(limpio.split(" as ")[-1].strip())
            exports_por_archivo[ruta.resolve()] = ex

        rotos = []
        for ruta in archivos:
            src = ruta.read_text(encoding="utf-8")
            for bloque, rel in import_re.findall(src):
                destino = (ruta.parent / rel).resolve()
                if destino not in exports_por_archivo:
                    rotos.append(f"{ruta.relative_to(WEB)} -> destino inexistente {rel}")
                    continue
                for parte in bloque.split(","):
                    limpio = parte.strip()
                    if not limpio:
                        continue
                    nombre = limpio.split(" as ")[0].strip()
                    if nombre not in exports_por_archivo[destino]:
                        rotos.append(f"{ruta.relative_to(WEB)} importa '{nombre}' que no exporta {destino.relative_to(WEB)}")
        self.assertEqual(rotos, [], "Imports ES rotos:\n" + "\n".join(rotos))

        if shutil.which("node"):
            programa = (
                "class FakeNode {}\n"
                "const el = () => ({ addEventListener: () => {}, querySelectorAll: () => [], "
                "querySelector: () => null, prepend: () => {}, replaceChildren: () => {}, "
                "classList: { toggle: () => {}, contains: () => false }, setAttribute: () => {}, "
                "removeAttribute: () => {}, append: () => {}, dataset: {} });\n"
                "globalThis.Node = FakeNode;\n"
                "globalThis.document = { getElementById: el, querySelector: () => null, querySelectorAll: () => [], "
                "addEventListener: () => {}, documentElement: {}, createElement: el, createElementNS: el, "
                "createTextNode: () => new FakeNode() };\n"
                "globalThis.window = { addEventListener: () => {}, scrollTo: () => {} };\n"
                "globalThis.location = { hash: '#/conectar', pathname: '/' };\n"
                "globalThis.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };\n"
                "globalThis.history = { replaceState: () => {} };\n"
                "globalThis.fetch = async () => ({ ok: false, status: 500, json: async () => ({}) });\n"
                f"await import({(WEB / 'js' / 'app.js').resolve().as_uri()!r});\n"
            )
            r = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr or r.stdout)


if __name__ == "__main__":
    unittest.main()
