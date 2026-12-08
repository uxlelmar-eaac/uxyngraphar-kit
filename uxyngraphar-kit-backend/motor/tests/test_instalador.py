"""Pruebas del instalador de una línea contra una «release» falsa servida en 127.0.0.1 (sin internet)."""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1]
BACKEND = MOTOR.parent                      # uxyngraphar-kit-backend/
RAIZ = BACKEND.parent                       # raíz del repo (contiene uxyngraphar-kit-frontend/)
sys.path.insert(0, str(MOTOR / "distribucion"))
_spec = importlib.util.spec_from_file_location("publicar_uxy", MOTOR / "distribucion" / "publicar.py")
publicar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(publicar)

import arranque  # noqa: E402

VERSION = publicar.comprobar_version("")
WINDOWS = os.name == "nt"


def publicar_version(destino: Path, version: str = VERSION, cambiar=None) -> Path:
    """Genera los archivos de una release. Para otra versión (o con `cambiar(motor)`, que altera la copia), copia el
    kit (backend más frontend), cambia VERSION y añade su entrada al CHANGELOG."""
    if version == VERSION and cambiar is None:
        publicar.publicar(destino)
        return destino
    copia = destino.parent / f"src-{version}"
    ign = shutil.ignore_patterns("__pycache__", "*.pyc", ".decisiones")
    for sub in ("motor", "governance-systems", "locales"):
        src = BACKEND / sub
        if src.is_dir():
            shutil.copytree(src, copia / "uxyngraphar-kit-backend" / sub, ignore=ign)
    frontend = RAIZ / "uxyngraphar-kit-frontend"
    if frontend.is_dir():
        shutil.copytree(frontend, copia / "uxyngraphar-kit-frontend", ignore=ign)
    motor = copia / "uxyngraphar-kit-backend" / "motor"
    (motor / "VERSION").write_text(version + "\n", encoding="utf-8")
    changelog = motor / "CHANGELOG.md"
    if f"## {version}\n" not in changelog.read_text(encoding="utf-8"):
        changelog.write_text(changelog.read_text(encoding="utf-8") + f"\n## {version}\n\n- Versión de prueba.\n", encoding="utf-8")
    if cambiar:
        cambiar(motor)
    r = subprocess.run([sys.executable, str(motor / "distribucion" / "publicar.py"), "--salida", str(destino)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return destino


class Entorno(unittest.TestCase):
    """Servidor con /download/vX/… y /latest/download/…, y un HOME falso para cada prueba."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = Path(self._t.name)
        self.srv = self.t / "srv"
        self.home = self.t / "home"
        self.home.mkdir()
        manejador = functools.partial(type("Q", (SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(self.srv))
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), manejador)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.uxy = self.home / ".uxyngraphar-local"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("UXYNGRAPHAR_")}
        (self.t / "tmp").mkdir()
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), SHELL="/bin/bash", UXYNGRAPHAR_URL_BASE=self.base, PYTHONIOENCODING="utf-8",
                        TMPDIR=str(self.t / "tmp"), TEMP=str(self.t / "tmp"), TMP=str(self.t / "tmp"))
        if WINDOWS:   # en Windows no tocamos el PATH real del usuario de la máquina de pruebas
            self.env.update(UXYNGRAPHAR_HOME=str(self.uxy), UXYNGRAPHAR_SIN_PATH="1")

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self._t.cleanup()

    def servir(self, version: str = VERSION, ultima: bool = True, cambiar=None) -> Path:
        dist = publicar_version(self.t / f"dist-{version}", version, cambiar)
        for d in [self.srv / "download" / f"v{version}"] + ([self.srv / "latest" / "download"] if ultima else []):
            shutil.copytree(dist, d, dirs_exist_ok=True)
        return dist

    def instalador(self, version: str = VERSION) -> bytes:
        return (self.srv / "download" / f"v{version}" / "instalar-uxyngraphar.py").read_bytes()

    def por_tuberia(self, codigo: bytes, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-", *args], input=codigo, capture_output=True, env=self.env, cwd=self.t)

    def lanzador(self) -> Path:
        return self.uxy / "bin" / "uxyngraphar-lanzador.py" if WINDOWS else self.home / ".local" / "bin" / "uxyngraphar"

    def perfil(self) -> Path:
        """Archivo de inicio de la terminal que tocó el instalador (.bashrc en Linux, .bash_profile en macOS)."""
        import json
        return Path(json.loads((self.uxy / "instalacion.json").read_text(encoding="utf-8"))["perfil"])

    def uxyngraphar(self, *args: str) -> subprocess.CompletedProcess:
        # stdin=DEVNULL: sin heredar la TTY del desarrollador (si no, «desinstalar» cree que puede preguntar y
        # no devuelve 2 como en CI). Misma semántica que un agente o un pipeline.
        return subprocess.run(
            [sys.executable, str(self.lanzador()), *args],
            capture_output=True,
            text=True,
            env=self.env,
            encoding="utf-8",
            stdin=subprocess.DEVNULL,
        )


class TestPublicado(Entorno):
    def test_ascii_python36_y_main_al_final(self):
        codigo = self.servir() and self.instalador()
        self.assertTrue(all(b < 128 for b in codigo), "el instalador publicado debe ser solo ASCII")
        import ast
        ast.parse(codigo.decode("ascii"), feature_version=(3, 6))
        self.assertTrue(codigo.rstrip().endswith(b"sys.exit(main())"))
        self.assertNotIn(b"solo-repositorio", codigo)
        self.assertIn(f'VERSION = "{VERSION}"'.encode(), codigo)

    def test_zip_sin_pruebas_vacio_y_reproducible(self):
        a = publicar_version(self.t / "a")
        b = publicar_version(self.t / "b")
        za = a / f"uxyngraphar-{VERSION}.zip"
        self.assertEqual(za.read_bytes(), (b / za.name).read_bytes())
        nombres = zipfile.ZipFile(za).namelist()
        self.assertFalse([n for n in nombres if "/motor/tests/" in n or "__pycache__" in n or "_cache/" in n])
        # el instalador llega vacío: de governance-systems/ solo va _base (protocolo y scripts/uxyn)
        raiz = f"uxyngraphar-{VERSION}/governance-systems/"
        self.assertEqual({n[len(raiz):].split("/")[0] for n in nombres if n.startswith(raiz)}, {"_base"})
        for rel in ("motor/uxyngraphar.py", "motor/VERSION", "motor/cli.py", "motor/remote.py", "motor/artefacto.py",
                    "motor/i18n.py", "locales/es/panel.json", "locales/en/panel.json",
                    "governance-systems/_base/scripts/uxyn/fichas.py",
                    "uxyngraphar-kit-frontend/index.html", "uxyngraphar-kit-frontend/js/app.js"):
            self.assertIn(f"uxyngraphar-{VERSION}/{rel}", nombres)


class TestInstalacion(Entorno):
    def test_home_propio_no_toca_local_bin_ni_perfil(self):
        """Con UXYNGRAPHAR_HOME propio (p. ej. una prueba en una carpeta temporal) el comando va dentro de esa carpeta."""
        self.servir()
        otra = self.t / "otra-casa"
        self.env.update(UXYNGRAPHAR_HOME=str(otra))
        self.env.pop("UXYNGRAPHAR_SIN_PATH", None)
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 0, r.stdout.decode() + r.stderr.decode())
        self.assertFalse((self.home / ".local" / "bin").exists(), "no debe escribir en el ~/.local/bin de la persona")
        self.assertFalse([p.name for p in self.home.iterdir() if p.name.startswith((".bash", ".profile", ".zsh"))])
        lanzador = otra / "bin" / ("uxyngraphar-lanzador.py" if WINDOWS else "uxyngraphar")
        self.assertTrue(lanzador.is_file())
        v = subprocess.run([sys.executable, str(lanzador), "version"], capture_output=True, text=True, env=self.env, encoding="utf-8")
        self.assertIn(VERSION, v.stdout)

    def test_instala_por_tuberia(self):
        self.servir()
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 0, r.stdout.decode() + r.stderr.decode())
        self.assertTrue((self.uxy / "versiones" / VERSION / ".completa").is_file())
        self.assertEqual((self.uxy / "actual").read_text().strip(), VERSION)
        v = self.uxyngraphar("version")
        self.assertEqual(v.returncode, 0, v.stderr)
        self.assertIn(VERSION, v.stdout)
        # El panel instalado debe encontrar uxyngraphar-kit-frontend/ junto a motor/ (parents[4]).
        motor_instalado = self.uxy / "versiones" / VERSION / "motor"
        chk = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, sys.argv[1]); import path_motor, panel; "
             "assert panel.WEB.is_dir(), panel.WEB; assert panel.static_file('/') is not None",
             str(motor_instalado)],
            capture_output=True, text=True, env=self.env, encoding="utf-8",
        )
        self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)
        if not WINDOWS:
            self.assertTrue(os.access(self.lanzador(), os.X_OK))
            self.assertIn(arranque.BLOQUE_INI, self.perfil().read_text())

    def test_sin_terminal_no_pregunta_por_accesos(self):
        """Por tubería y sin terminal no hay a quién preguntar: lo ofrece la bienvenida del panel."""
        self.servir()
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 0, r.stdout.decode() + r.stderr.decode())
        self.assertNotIn("Accesos directos", r.stdout.decode())
        import json
        self.assertFalse(json.loads((self.uxy / "ultima-instalacion.json").read_text(encoding="utf-8"))["accesos_preguntados"])

    @unittest.skipIf(WINDOWS or sys.platform == "darwin", "accesos de Linux")
    def test_accesos_pedidos_y_desinstalar_los_quita(self):
        self.servir()
        self.env.update(XDG_DATA_HOME=str(self.home / ".local" / "share"), XDG_CURRENT_DESKTOP="")
        r = self.por_tuberia(self.instalador(), "--accesos", "menu")
        self.assertEqual(r.returncode, 0, r.stdout.decode() + r.stderr.decode())
        menu = self.home / ".local" / "share" / "applications" / "uxyngraphar.desktop"
        self.assertIn(str(self.lanzador()), menu.read_text(encoding="utf-8"))
        self.assertTrue((self.uxy / "icono.png").is_file(), "el icono se copia fuera de versiones/ (que se podan)")
        self.assertEqual(self.uxyngraphar("desinstalar", "--si").returncode, 0)
        self.assertFalse(menu.exists())
        self.assertEqual(self.por_tuberia(self.instalador(), "--accesos", "nada").returncode, 2)

    @unittest.skipUnless(WINDOWS, "solo Windows")
    def test_lanzador_cmd_windows(self):
        self.servir()
        self.assertEqual(self.por_tuberia(self.instalador()).returncode, 0)
        cmd = self.uxy / "bin" / "uxyngraphar.cmd"
        r = subprocess.run([str(cmd), "version"], capture_output=True, text=True, env=self.env, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(VERSION, r.stdout)
        self.assertEqual(subprocess.run([str(cmd), "nada"], capture_output=True, env=self.env).returncode, 2, "el .cmd debe devolver el código de salida")

    @unittest.skipIf(WINDOWS or not shutil.which("curl"), "necesita curl en Linux/macOS")
    def test_curl_real_por_tuberia(self):
        self.servir()
        curl = subprocess.Popen(["curl", "-fsSL", f"{self.base}/latest/download/instalar-uxyngraphar.py"], stdout=subprocess.PIPE)
        r = subprocess.run([sys.executable, "-"], stdin=curl.stdout, capture_output=True, env=self.env)
        curl.wait()
        curl.stdout.close()
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        self.assertTrue((self.uxy / "versiones" / VERSION / ".completa").is_file())

    def test_segunda_vez_no_cambia_nada(self):
        self.servir()
        self.assertEqual(self.por_tuberia(self.instalador()).returncode, 0)
        marca = (self.uxy / "versiones" / VERSION / ".completa").stat().st_mtime_ns
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 0)
        self.assertIn("nada que actualizar", r.stdout.decode())
        self.assertEqual((self.uxy / "versiones" / VERSION / ".completa").stat().st_mtime_ns, marca)
        if not WINDOWS:
            self.assertEqual(self.perfil().read_text().count(arranque.BLOQUE_INI), 1)

    def test_mismo_numero_otra_huella_redescarga(self):
        """Si la carpeta local tiene el mismo X.Y.Z pero otra sha256 que la release, se sustituye."""
        self.servir()
        self.assertEqual(self.por_tuberia(self.instalador()).returncode, 0)
        completa = self.uxy / "versiones" / VERSION / ".completa"
        marca = __import__("json").loads(completa.read_text(encoding="utf-8"))
        marca["sha256"] = "0" * 64
        completa.write_text(__import__("json").dumps(marca, indent=2) + "\n", encoding="utf-8")
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 0, r.stdout.decode() + r.stderr.decode())
        self.assertIn("no coincide con la release", r.stdout.decode())
        nueva = __import__("json").loads(completa.read_text(encoding="utf-8"))
        zip_srv = self.srv / "download" / f"v{VERSION}" / f"uxyngraphar-{VERSION}.zip"
        self.assertEqual(nueva["sha256"], hashlib.sha256(zip_srv.read_bytes()).hexdigest())

    def test_script_cortado_no_hace_nada(self):
        self.servir()
        codigo = self.instalador()
        ultima_linea = codigo.rstrip().rfind(b"\n")
        for corte in (len(codigo) // 4, len(codigo) // 2, ultima_linea, len(codigo.rstrip()) - 3):
            r = self.por_tuberia(codigo[:corte])
            self.assertFalse(self.uxy.exists(), f"cortado en {corte} escribió algo: {r.stdout!r}")
            self.assertNotIn(b"Descargando", r.stdout)

    def test_huella_incorrecta_no_instala(self):
        self.servir()
        z = self.srv / "download" / f"v{VERSION}" / f"uxyngraphar-{VERSION}.zip"
        z.write_bytes(z.read_bytes()[:-10] + b"0123456789")
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 1)
        self.assertIn("huella", r.stderr.decode())
        self.assertFalse((self.uxy / "versiones" / VERSION).exists())
        self.assertFalse((self.uxy / "actual").exists())

    def test_zip_con_ruta_peligrosa_no_instala(self):
        self.servir()
        d = self.srv / "download" / f"v{VERSION}"
        z = d / f"uxyngraphar-{VERSION}.zip"
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr(f"uxyngraphar-{VERSION}/../../malo.txt", "x")
        sumas = (d / "SHA256SUMS").read_text().splitlines()
        nueva = hashlib.sha256(z.read_bytes()).hexdigest()
        (d / "SHA256SUMS").write_text("\n".join(f"{nueva}  {z.name}" if l.endswith(z.name) else l for l in sumas) + "\n")
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 1)
        self.assertIn("ruta no permitida", r.stderr.decode())
        self.assertFalse(any(self.t.rglob("malo.txt")))

    def test_sin_red_explica_y_no_deja_nada(self):
        self.servir()
        codigo = self.instalador()
        self.env["UXYNGRAPHAR_URL_BASE"] = "http://127.0.0.1:9"
        r = self.por_tuberia(codigo)
        self.assertEqual(r.returncode, 1)
        self.assertIn("No pude descargar", r.stderr.decode())
        self.assertFalse((self.uxy / "versiones" / VERSION).exists())

    def test_version_inexistente(self):
        self.servir()
        r = self.por_tuberia(self.instalador(), "--version", "9.9.9")
        self.assertEqual(r.returncode, 1)
        self.assertIn("404", r.stderr.decode())

    def test_restos_de_un_corte_se_limpian(self):
        self.servir()
        (self.uxy / "versiones" / f"{VERSION}.tmp").mkdir(parents=True)
        (self.uxy / ".descarga-viejo").mkdir()
        self.assertEqual(self.por_tuberia(self.instalador()).returncode, 0)
        self.assertFalse((self.uxy / "versiones" / f"{VERSION}.tmp").exists())
        self.assertFalse((self.uxy / ".descarga-viejo").exists())

    def test_candado(self):
        self.servir()
        self.uxy.mkdir()
        candado = self.uxy / ".instalando"
        candado.touch()
        r = self.por_tuberia(self.instalador())
        self.assertEqual(r.returncode, 1)
        self.assertIn("otra instalación", r.stderr.decode())
        hace_una_hora = time.time() - 3600
        os.utime(candado, (hace_una_hora, hace_una_hora))
        self.assertEqual(self.por_tuberia(self.instalador()).returncode, 0)
        self.assertFalse(candado.exists())


class TestPiezas(unittest.TestCase):
    def test_python_viejo(self):
        self.assertIn("3.10", arranque.problema_python((3, 9, 6)))
        self.assertEqual(arranque.problema_python((3, 12, 0)), "")

    def test_perfil_ida_y_vuelta(self):
        with tempfile.TemporaryDirectory() as t:
            perfil = Path(t) / ".bashrc"
            perfil.write_text("alias ll='ls -l'\n")
            antiguo = dict(os.environ)
            os.environ.update(HOME=t, USERPROFILE=t, SHELL="/bin/bash")
            try:
                ruta = arranque.agregar_a_perfil(os.path.join(t, ".local", "bin"))
                arranque.agregar_a_perfil(os.path.join(t, ".local", "bin"))
                self.assertEqual(Path(ruta).read_text().count(arranque.BLOQUE_INI), 1)
                self.assertTrue(arranque.quitar_de_perfil(ruta))
                self.assertEqual(perfil.read_text(), "alias ll='ls -l'\n")
            finally:
                os.environ.clear()
                os.environ.update(antiguo)

    def test_rutas_del_zip(self):
        p = "uxyngraphar-1.0.0/"
        self.assertTrue(arranque.ruta_segura(p + "motor/cli.py", p))
        for mala in (p + "../x", "/etc/passwd", "otra/x", p + "a\\..\\x", "C:/x", p + "a//b"):
            self.assertFalse(arranque.ruta_segura(mala, p), mala)


if __name__ == "__main__":
    unittest.main()
