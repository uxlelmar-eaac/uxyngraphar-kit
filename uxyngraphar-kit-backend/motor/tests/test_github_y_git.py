"""Interruptor «subir uxyngraphar a git» y respaldo en GitHub (general y propio de cada sistema), con un GitHub falso."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

import _paths as _rutas  # noqa: F401
import kit_home
import cli
import git_ignorar
import github_backup as rg
import rutas_panel

WEB = Path(__file__).resolve().parents[3] / "uxyngraphar-kit-frontend"
TOKEN = "github_pat_" + "x" * 40


# ── interruptor de git ────────────────────────────────────────────────────────────────────────────────────────

class PruebasGitIgnorar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        (self.p / ".uxyngraphar").mkdir()
        (self.p / ".uxyngraphar" / "indice.uxyn.md").write_text("x", encoding="utf-8")

    def gitignore(self) -> str:
        return (self.p / ".gitignore").read_bytes().decode()

    def test_encender_y_apagar_conserva_lo_de_la_persona(self):
        (self.p / ".gitignore").write_bytes(b"node_modules/\n# mio\n.env")
        r = git_ignorar.cambiar(self.p, True)
        self.assertTrue(r["ignorado"] and r["cambiado"])
        self.assertIn("/.uxyngraphar/", self.gitignore())
        self.assertTrue(self.gitignore().startswith("node_modules/\n# mio\n.env\n# >>> uxyngraphar"))
        self.assertFalse(git_ignorar.cambiar(self.p, True)["cambiado"])      # idempotente
        self.assertEqual(self.gitignore().count(git_ignorar.INICIO), 1)
        r = git_ignorar.cambiar(self.p, False)
        self.assertFalse(r["ignorado"])
        self.assertEqual(self.gitignore(), "node_modules/\n# mio\n.env\n")
        self.assertFalse(git_ignorar.cambiar(self.p, False)["cambiado"])

    def test_sin_gitignore_lo_crea_y_al_apagar_lo_quita(self):
        git_ignorar.cambiar(self.p, True)
        self.assertTrue((self.p / ".gitignore").is_file())
        self.assertTrue(git_ignorar.estado(self.p)["ignorado"])
        git_ignorar.cambiar(self.p, False)
        self.assertFalse((self.p / ".gitignore").exists())

    def test_respeta_crlf(self):
        (self.p / ".gitignore").write_bytes(b"dist\r\n")
        git_ignorar.cambiar(self.p, True)
        self.assertNotIn("\n", self.gitignore().replace("\r\n", ""))
        git_ignorar.cambiar(self.p, False)
        self.assertEqual(self.gitignore(), "dist\r\n")

    def test_bloque_incompleto_no_se_toca(self):
        (self.p / ".gitignore").write_text(f"a\n{git_ignorar.INICIO}\n/.uxyngraphar/\n", encoding="utf-8")
        antes = self.gitignore()
        with self.assertRaises(ValueError):
            git_ignorar.cambiar(self.p, False)
        self.assertEqual(self.gitignore(), antes)

    @unittest.skipUnless(shutil.which("git"), "sin git")
    def test_dejar_de_seguir_saca_del_indice_sin_borrar(self):
        entorno = {**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@b", "GIT_COMMITTER_NAME": "a",
                   "GIT_COMMITTER_EMAIL": "a@b"}
        for orden in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "i"]):
            subprocess.run(orden, cwd=self.p, check=True, env=entorno, capture_output=True)
        r = git_ignorar.cambiar(self.p, True)
        self.assertEqual(r["seguidos"], 1)
        r = git_ignorar.cambiar(self.p, True, dejar_de_seguir=True)
        self.assertEqual((r["dejados_de_seguir"], r["seguidos"]), (1, 0))
        self.assertTrue((self.p / ".uxyngraphar" / "indice.uxyn.md").is_file())

    def test_cli(self):
        salida = io.StringIO()
        with redirect_stdout(salida):
            self.assertEqual(cli.main(["git", "ignorar", "--repo", str(self.p)]), 0)
            self.assertEqual(cli.main(["git", "--repo", str(self.p)]), 0)
            self.assertEqual(cli.main(["git", "subir", "--repo", str(self.p)]), 0)
        texto = salida.getvalue()
        self.assertIn("git ignora .uxyngraphar/", texto)
        self.assertIn("se sube a git", texto)


# ── GitHub falso ──────────────────────────────────────────────────────────────────────────────────────────────

def _sha(datos: bytes) -> str:
    return hashlib.sha1(datos, usedforsecurity=False).hexdigest()


class GitHubFalso:
    def __init__(self, privado=True, vacio=True, acceso="total", alcances=None, login="yo"):
        self.blobs: dict[str, bytes] = {}
        self.arboles: dict[str, dict[str, str]] = {}
        self.commits: dict[str, dict] = {}
        self.refs: dict[str, str] = {}
        # acceso del TOKEN al repositorio: «total», «lectura» (sin Contents: write) o «ninguno» (no lo ve: 404 si es privado)
        self.privado, self.acceso, self.token, self.login = privado, acceso, TOKEN, login
        self.alcances = alcances          # token clásico: su cabecera X-OAuth-Scopes
        self.sso = False
        self.pedidos: list[str] = []
        if not vacio:
            self._commit({"OTRO.md": self._blob(b"de la persona\n")}, None, "inicio", "main")

    def _blob(self, datos: bytes) -> str:
        sha = _sha(b"blob %d\0" % len(datos) + datos)
        self.blobs[sha] = datos
        return sha

    def _arbol(self, entradas: dict[str, str]) -> str:
        sha = _sha(json.dumps(sorted(entradas.items())).encode())
        self.arboles[sha] = dict(entradas)
        return sha

    def _commit(self, entradas, padre, mensaje, rama=None) -> str:
        arbol = self._arbol(entradas)
        sha = _sha(f"{arbol}{padre}{mensaje}{len(self.commits)}".encode())
        self.commits[sha] = {"tree": arbol, "parents": [padre] if padre else [], "message": mensaje}
        if rama:
            self.refs[rama] = sha
        return sha

    def archivos(self, rama="main") -> dict[str, bytes]:
        arbol = self.arboles[self.commits[self.refs[rama]]["tree"]]
        return {p: self.blobs[s] for p, s in arbol.items()}

    def cabeceras(self) -> dict:
        return {} if self.alcances is None else {"X-OAuth-Scopes": self.alcances}

    def responder(self, metodo: str, ruta: str, cuerpo: dict, token: str):
        self.pedidos.append(f"{metodo} {ruta}")
        if token != f"Bearer {self.token}":
            return 401, {"message": "Bad credentials"}
        partes = urlparse(ruta)
        if partes.path == "/user":
            return 200, {"login": self.login}
        if self.sso:
            return 403, {"message": "Resource protected by organization SAML enforcement."}, {"X-GitHub-SSO": "required; url=x"}
        if self.acceso == "ninguno" and self.privado:
            return 404, {"message": "Not Found"}
        p = partes.path.split("/")[4:]   # /repos/o/r/...
        if not p:
            return 200, {"full_name": "/".join(partes.path.split("/")[2:4]), "private": self.privado,
                         "default_branch": "main", "permissions": {"admin": True, "push": True}}   # los de la PERSONA
        if metodo != "GET" and self.acceso != "total":
            return 403, {"message": "Resource not accessible by personal access token"}
        if p[0] == "contents" and metodo == "PUT" and "content" not in cuerpo:
            return 422, {"message": "Invalid request. \"content\" wasn't supplied."}
        if p[0] == "commits":
            return (409, {"message": "Git Repository is empty."}) if not self.refs else (200, [])
        if p[0] == "contents" and metodo == "PUT":
            datos = base64.b64decode(cuerpo["content"])
            self._commit({"/".join(p[1:]): self._blob(datos)}, None, cuerpo["message"], cuerpo["branch"])
            return 201, {}
        if p[0] != "git":
            return 404, {"message": "Not Found"}
        if not self.refs:
            return 409, {"message": "Git Repository is empty."}
        tipo, resto = p[1], p[2:]
        if tipo == "ref" and metodo == "GET":
            rama = "/".join(resto[1:])
            return (200, {"object": {"sha": self.refs[rama]}}) if rama in self.refs else (404, {"message": "Not Found"})
        if tipo == "commits" and metodo == "GET":
            return 200, {"tree": {"sha": self.commits[resto[0]]["tree"]}}
        if tipo == "trees" and metodo == "GET":
            return 200, {"tree": [{"path": k, "sha": v, "type": "blob"} for k, v in self.arboles[resto[0]].items()]}
        if tipo == "blobs" and metodo == "POST":
            datos = cuerpo["content"].encode() if cuerpo.get("encoding") == "utf-8" else base64.b64decode(cuerpo["content"])
            return 201, {"sha": self._blob(datos)}
        if tipo == "blobs" and metodo == "GET":
            return 200, {"content": base64.b64encode(self.blobs[resto[0]]).decode()}
        if tipo == "trees" and metodo == "POST":
            entradas = dict(self.arboles[cuerpo["base_tree"]])
            for e in cuerpo["tree"]:
                if e["sha"] is None:
                    entradas.pop(e["path"], None)
                else:
                    entradas[e["path"]] = e["sha"]
            return 201, {"sha": self._arbol(entradas)}
        if tipo == "commits" and metodo == "POST":
            sha = _sha(json.dumps(cuerpo).encode() + str(len(self.commits)).encode())
            self.commits[sha] = {"tree": cuerpo["tree"], "parents": cuerpo["parents"], "message": cuerpo["message"]}
            return 201, {"sha": sha}
        if tipo == "refs" and metodo == "PATCH":
            self.refs["/".join(resto[1:])] = cuerpo["sha"]
            return 200, {}
        if tipo == "refs" and metodo == "POST":
            self.refs[cuerpo["ref"].removeprefix("refs/heads/")] = cuerpo["sha"]
            return 201, {}
        return 404, {"message": "Not Found"}


class ConGitHubFalso(unittest.TestCase):
    """Casa, catálogo y GitHub falsos para cada prueba."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.cat = base / "catalogo"
        for pid in ("demo", "otro"):
            self.sistema(pid)
        entorno = {"UXYNGRAPHAR_HOME": str(base / "casa"), "UXYNGRAPHAR_CATALOGO": str(self.cat)}
        parche = mock.patch.dict(os.environ, entorno)
        parche.start()
        self.addCleanup(parche.stop)
        (base / "casa" / "flujos").mkdir(parents=True)
        (base / "casa" / "flujos" / "mi-flow.json").write_text('{"nombre": "Mi flujo", "sistemas": ["demo"]}', encoding="utf-8")
        self.gh = GitHubFalso()
        self.servir(self.gh)

    def sistema(self, pid: str) -> Path:
        c = self.cat / pid
        c.mkdir(parents=True)
        (c / "sistema.uxyn.json").write_text(json.dumps({"id": pid, "version": "1.0.0", "titulo": pid}), encoding="utf-8")
        (c / "sistema.uxyn.md").write_bytes(f"# {pid}\n".encode())
        return c

    def servir(self, gh: GitHubFalso):
        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _todo(self):
                largo = int(self.headers.get("Content-Length") or 0)
                cuerpo = json.loads(self.rfile.read(largo) or b"{}") if largo else {}
                codigo, datos, *extra = gh.responder(self.command, self.path, cuerpo, self.headers.get("Authorization", ""))
                texto = json.dumps(datos).encode()
                self.send_response(codigo)
                for clave, valor in {**gh.cabeceras(), **(extra[0] if extra else {})}.items():
                    self.send_header(clave, valor)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(texto)))
                self.end_headers()
                self.wfile.write(texto)

            do_GET = do_POST = do_PATCH = do_PUT = _todo

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        parche = mock.patch.dict(os.environ, {"UXYNGRAPHAR_GITHUB_API": f"http://127.0.0.1:{srv.server_address[1]}"})
        parche.start()
        self.addCleanup(parche.stop)


class PruebasConfiguracion(ConGitHubFalso):
    def test_guardar_valida_y_nunca_devuelve_el_token(self):
        with self.assertRaises(ValueError):
            rg.guardar("general", "https://gitlab.com/yo/x", TOKEN)
        with self.assertRaises(ValueError):
            rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "cada-hora")
        with self.assertRaises(ValueError):
            rg.guardar("general", "https://github.com/yo/respaldo")        # sin token
        c = rg.guardar("general", "git@github.com:yo/respaldo.git", TOKEN, "diaria")
        self.assertEqual(c["general"]["repo"], "https://github.com/yo/respaldo")
        self.assertEqual(c["general"]["token_final"], TOKEN[-4:])
        self.assertNotIn(TOKEN, json.dumps(c))
        self.assertNotIn(TOKEN, json.dumps(rutas_panel.GET["/api/github"]({})))
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE((kit_home.carpeta() / rg.ARCHIVO).stat().st_mode), 0o600)
        rg.guardar("general", "https://github.com/yo/respaldo", None, "semanal")   # sin token: conserva el guardado
        self.assertEqual(kit_home.leer_json(rg.ARCHIVO, {})["general"]["token"], TOKEN)
        self.assertNotIn(TOKEN, (kit_home.carpeta() / rg.ESTADO).read_text(encoding="utf-8") if (kit_home.carpeta() / rg.ESTADO).exists() else "")

    def test_sistema_inexistente(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            rg.guardar("no-existe", "https://github.com/yo/x", TOKEN)

    def test_probar(self):
        r = rg.probar("general", "https://github.com/yo/respaldo", TOKEN)
        self.assertTrue(r["ok"])
        self.assertNotIn("público", r["aviso"])
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", "https://github.com/yo/respaldo", "github_pat_malo")
        self.assertIn("token", str(e.exception))
        self.gh.acceso = "lectura"
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", "https://github.com/yo/respaldo", TOKEN)
        self.assertIn("Contents: Read and write", str(e.exception))


class PruebasRepositorioPrivado(ConGitHubFalso):
    """Repositorios privados: GitHub responde 404 (no 403) cuando el token no los ve, y el permiso «push» del
    repositorio es el de la PERSONA, no el del token: la prueba de conexión tiene que comprobar de verdad."""

    REPO = "https://github.com/yo/respaldo"

    def test_privado_vacio_con_acceso_lee_y_escribe(self):
        r = rg.probar("general", self.REPO, TOKEN)
        self.assertEqual((r["ok"], r["privado"], r["vacio"], r["escritura"]), (True, True, True, True))
        self.assertNotIn("público", r["aviso"])
        self.assertFalse(self.gh.refs)                          # la prueba no dejó nada en el repositorio
        rg.guardar("general", self.REPO, TOKEN, "manual")
        self.assertTrue(rg.respaldar("general")["commit"])
        self.assertIn("sistemas/demo/sistema.uxyn.md", self.gh.archivos())

    def test_privado_con_contenido_no_cambia_nada_al_probar(self):
        self.gh = GitHubFalso(vacio=False)
        self.servir(self.gh)
        antes = dict(self.gh.refs)
        r = rg.probar("general", self.REPO, TOKEN)
        self.assertEqual((r["vacio"], r["escritura"]), (False, True))
        self.assertEqual(self.gh.refs, antes)
        self.assertEqual(set(self.gh.archivos()), {"OTRO.md"})

    def test_token_sin_acceso_al_privado_explica_que_hacer(self):
        self.gh.acceso = "ninguno"
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", self.REPO, TOKEN)
        texto = str(e.exception)
        self.assertIn("Only select repositories", texto)
        self.assertIn("yo/respaldo", texto)
        self.assertIn("(de yo)", texto)
        self.assertNotIn(TOKEN, texto)
        rg.guardar("general", self.REPO, TOKEN, "manual")
        with self.assertRaises(rg.ErrorGitHub):
            rg.respaldar("general")
        self.assertIn("Only select repositories", rg.configuracion()["estado_general"]["error"])

    def test_repositorio_de_otra_cuenta_u_organizacion(self):
        self.gh.acceso = "ninguno"
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", "https://github.com/mi-org/respaldo", TOKEN)
        self.assertIn("Resource owner", str(e.exception))

    def test_token_clasico_sin_repo(self):
        self.gh.token, self.gh.alcances, self.gh.acceso = "ghp_" + "c" * 36, "public_repo, workflow", "ninguno"
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", self.REPO, self.gh.token)
        self.assertIn("token clásico", str(e.exception))
        self.gh.alcances, self.gh.acceso = "repo", "total"
        self.assertTrue(rg.probar("general", self.REPO, self.gh.token)["escritura"])

    def test_solo_lectura_falla_al_probar_y_al_respaldar(self):
        self.gh = GitHubFalso(vacio=False, acceso="lectura")
        self.servir(self.gh)
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", self.REPO, TOKEN)
        self.assertIn("no escribir", str(e.exception))
        rg.guardar("general", self.REPO, TOKEN, "manual")
        with self.assertRaises(rg.ErrorGitHub):
            rg.respaldar("general")
        self.assertIn("Contents: Read and write", rg.configuracion()["estado_general"]["error"])

    def test_solo_lectura_en_repositorio_vacio(self):
        self.gh.acceso = "lectura"
        with self.assertRaises(rg.ErrorGitHub):
            rg.probar("general", self.REPO, TOKEN)

    def test_sso_de_organizacion(self):
        self.gh.sso = True
        with self.assertRaises(rg.ErrorGitHub) as e:
            rg.probar("general", self.REPO, TOKEN)
        self.assertIn("SSO", str(e.exception))

    def test_publico_avisa(self):
        self.gh.privado = False
        self.assertIn("público", rg.probar("general", self.REPO, TOKEN)["aviso"])


class PruebasEnlaceToken(unittest.TestCase):
    def test_url_con_todo_listo(self):
        from urllib.parse import parse_qs
        url = rg.url_token("https://github.com/yo/mis-sistemas")
        self.assertTrue(url.startswith("https://github.com/settings/personal-access-tokens/new?"))
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        self.assertEqual((q["contents"], q["metadata"], q["target_name"], q["expires_in"]), ("write", "read", "yo", "366"))
        self.assertTrue(q["name"].startswith("uxyngraphar mis-sistemas"))
        self.assertLessEqual(len(q["name"]), 40)
        self.assertIn("yo/mis-sistemas", q["description"])
        sin = {k: v[0] for k, v in parse_qs(urlparse(rg.url_token("")).query).items()}
        self.assertNotIn("target_name", sin)
        largo = {k: v[0] for k, v in parse_qs(urlparse(rg.url_token("https://github.com/yo/" + "x" * 90)).query).items()}
        self.assertLessEqual(len(largo["name"]), 40)


class PruebasRespaldo(ConGitHubFalso):
    def test_respaldo_general_un_commit_sin_secretos(self):
        (self.cat / "demo" / ".env").write_text("CLAVE=1\n", encoding="utf-8")
        (self.cat / "demo" / "notas.md").write_text(f"mi token {TOKEN}\n", encoding="utf-8")
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "manual")
        r = rg.respaldar("general")
        self.assertTrue(r["commit"])
        archivos = self.gh.archivos()
        self.assertIn("sistemas/demo/sistema.uxyn.md", archivos)
        self.assertIn("sistemas/otro/sistema.uxyn.json", archivos)
        self.assertIn("flujos/mi-flow.json", archivos)
        self.assertIn(rg.MANIFIESTO, archivos)
        self.assertNotIn("sistemas/demo/.env", archivos)
        self.assertNotIn("sistemas/demo/notas.md", archivos)
        self.assertIn("sistemas/demo/notas.md", r["omitidos"])
        self.assertFalse(any(TOKEN.encode() in v for v in archivos.values()))
        # sin cambios: no hay commit
        commits = len(self.gh.commits)
        self.assertIsNone(rg.respaldar("general")["commit"])
        self.assertEqual(len(self.gh.commits), commits)
        estado = rg.configuracion()["estado_general"]
        self.assertEqual(estado["resultado"], "sin_cambios")

    def test_cambios_y_borrados_respetan_lo_ajeno(self):
        self.gh = GitHubFalso(vacio=False)
        self.servir(self.gh)
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "manual")
        rg.respaldar("general")
        (self.cat / "demo" / "sistema.uxyn.md").write_bytes(b"# demo v2\n")
        shutil.rmtree(self.cat / "otro")
        r = rg.respaldar("general")
        self.assertEqual((r["cambiados"] >= 1, r["borrados"]), (True, 2))
        archivos = self.gh.archivos()
        self.assertEqual(archivos["sistemas/demo/sistema.uxyn.md"], b"# demo v2\n")
        self.assertNotIn("sistemas/otro/sistema.uxyn.md", archivos)
        self.assertEqual(archivos["OTRO.md"], b"de la persona\n")   # lo que no subió uxyngraphar no se toca

    def test_sistema_con_repositorio_propio(self):
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "manual")
        rg.guardar("demo", "https://github.com/yo/demo", TOKEN, "manual")
        rg.respaldar("demo")
        self.assertIn("sistema.uxyn.md", self.gh.archivos())          # en la raíz
        self.assertNotIn("sistemas/otro/sistema.uxyn.md", self.gh.archivos())
        contenido, _ = rg._contenido("general")
        self.assertFalse(any(k.startswith("sistemas/demo/") for k in contenido))
        rg.quitar("demo")                                         # vuelve a la general
        contenido, _ = rg._contenido("general")
        self.assertTrue(any(k.startswith("sistemas/demo/") for k in contenido))
        self.assertNotIn("demo", rg.configuracion()["sistemas"])

    def test_error_queda_en_el_estado(self):
        rg.guardar("general", "https://github.com/yo/respaldo", "github_pat_" + "y" * 40, "manual")
        with self.assertRaises(rg.ErrorGitHub):
            rg.respaldar("general")
        estado = rg.configuracion()["estado_general"]
        self.assertEqual(estado["resultado"], "error")
        self.assertIn("token", estado["error"])

    def test_rutas_del_panel(self):
        rutas_panel.POST["/api/github/save"]({"repo": "https://github.com/yo/respaldo", "token": TOKEN, "frecuencia": "manual"})
        r = rutas_panel.POST["/api/github/backup"]({})
        self.assertTrue(r["commit"])
        self.assertTrue(rutas_panel.POST["/api/github/test"]({})["ok"])
        self.assertIsNone(rutas_panel.POST["/api/github/remove"]({})["general"])
        for ruta in ("/api/github/save", "/api/github/remove", "/api/github/backup", "/api/repo/git"):
            self.assertIn(ruta, rutas_panel.AUDITADAS)


class PruebasProgramado(ConGitHubFalso):
    def test_frecuencias(self):
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "manual")
        self.assertEqual(rg.pendientes(), [])
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "cambio")
        self.assertEqual(rg.pendientes(), ["general"])
        self.assertEqual(rg.si_toca()[0]["ok"], True)
        self.assertEqual(rg.pendientes(), [])                     # nada cambió desde entonces
        (self.cat / "demo" / "nuevo.md").write_text("n\n", encoding="utf-8")
        ahora = rg.time.time()
        self.assertEqual(rg.pendientes(ahora + 5), [])             # agrupa cambios seguidos
        self.assertEqual(rg.pendientes(ahora + rg.ESPERA_CAMBIO + 1), ["general"])
        rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "diaria")
        self.assertEqual(rg.pendientes(ahora + 3600), [])
        self.assertEqual(rg.pendientes(ahora + 25 * 3600), ["general"])

    def test_tras_un_error_espera(self):
        rg.guardar("general", "https://github.com/yo/respaldo", "github_pat_" + "z" * 40, "cambio")
        self.assertFalse(rg.si_toca()[0]["ok"])
        self.assertEqual(rg.pendientes(), [])
        self.assertEqual(rg.pendientes(rg.time.time() + rg.ESPERA_TRAS_ERROR + 1), ["general"])

    def test_cli_respaldo(self):
        salida = io.StringIO()
        with redirect_stdout(salida), mock.patch.dict(os.environ, {"UXYNGRAPHAR_GITHUB_TOKEN": TOKEN}):
            self.assertEqual(cli.main(["respaldo", "configurar", "--repo", "https://github.com/yo/respaldo", "--frecuencia", "manual"]), 0)
            self.assertEqual(cli.main(["respaldo", "probar"]), 0)
            self.assertEqual(cli.main(["respaldo", "ahora"]), 0)
            self.assertEqual(cli.main(["respaldo"]), 0)
        texto = salida.getvalue()
        self.assertIn("Conexión correcta", texto)
        self.assertIn("puede leer y escribir", texto)
        self.assertIn("Respaldo general hecho", texto)
        self.assertNotIn(TOKEN, texto)

    def test_cli_token_y_configurar_con_token_sin_acceso(self):
        salida = io.StringIO()
        with redirect_stdout(salida):
            self.assertEqual(cli.main(["respaldo", "token", "--repo", "https://github.com/yo/respaldo"]), 0)
        self.assertIn("personal-access-tokens/new?", salida.getvalue())
        self.assertIn("SOLO al repositorio", salida.getvalue())
        self.gh.acceso = "ninguno"
        errores = io.StringIO()
        with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", errores), \
                mock.patch.dict(os.environ, {"UXYNGRAPHAR_GITHUB_TOKEN": TOKEN}):
            self.assertEqual(cli.main(["respaldo", "configurar", "--repo", "https://github.com/yo/respaldo"]), 1)
        self.assertIn("Only select repositories", errores.getvalue())
        self.assertNotIn(TOKEN, errores.getvalue())

    def test_la_cli_lanza_el_respaldo_en_fondo_solo_si_toca(self):
        antes = os.environ.pop("UXYNGRAPHAR_SIN_RESPALDO_AUTO", None)
        try:
            with mock.patch.object(rg.subprocess, "Popen") as popen:
                self.assertFalse(rg.lanzar_en_fondo())
                rg.guardar("general", "https://github.com/yo/respaldo", TOKEN, "cambio")
                self.assertTrue(rg.lanzar_en_fondo())
                self.assertIn("si-toca", popen.call_args[0][0])
                self.assertEqual(Path(popen.call_args[0][0][1]).name, "uxyngraphar.py")
                self.assertEqual(Path(popen.call_args[0][0][1]).parent.name, "motor")
        finally:
            if antes is not None:
                os.environ["UXYNGRAPHAR_SIN_RESPALDO_AUTO"] = antes


class PruebasPanelWeb(unittest.TestCase):
    def test_vistas(self):
        github = (WEB / "js" / "views" / "github.js").read_text(encoding="utf-8")
        panel_es = (Path(__file__).resolve().parents[2] / "locales" / "es" / "panel.json").read_text(encoding="utf-8")
        for texto in ("github.test_connection", "github.backup_now", "github.use_general_cfg", "github.git_switch_label",
                      "/api/github/save", "/api/repo/git", 'type: "password"', "personal-access-tokens/new",
                      'contents: "write"', "target_name", 'target: "_blank"'):
            self.assertIn(texto, github)
        for texto in ("Only select repositories", "SOLO al repositorio"):
            self.assertIn(texto, panel_es)
        # 1.7.x: connections.js es solo agentes locales; GitHub vive en github.js / Mis sistemas.
        self.assertIn("agentes-pagina", (WEB / "js" / "views" / "connections.js").read_text(encoding="utf-8"))
        self.assertIn("Respaldo en GitHub…", (Path(__file__).resolve().parents[2] / "locales" / "es" / "panel.json").read_text(encoding="utf-8"))
        self.assertIn("interruptorGit", (WEB / "js" / "views" / "project.js").read_text(encoding="utf-8"))
        self.assertIn("role=switch", (WEB / "styles.css").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
