// Arranque del panel: navegación por #/sección, latido para que el servidor sepa que hay una pestaña abierta y cierre.
// Áreas: Inicio · Editor · Agentes · Conectar · MCP · Proyectos · Sistemas · Flujos · Cuenta.

import { canjearCodigo, VIENE_CON_CODIGO, BIENVENIDA_EN_URL, obtener, enviar, latir, cuandoSeDesconecte, cuandoPierdaSesion, esperarServidor } from "./api.js";
import { h, vaciar, icono, cargando, avisar, confirmar } from "./ui.js";
import { initI18n, setLocale, getLocale, t } from "./i18n/index.js";
import * as inicio from "./views/inicio.js";
import * as editor from "./views/editor.js";
import * as proyectos from "./views/proyectos.js";
import * as proyecto from "./views/proyecto.js";
import * as flujos from "./views/flujos.js";
import * as herramienta from "./views/herramienta.js";
import * as creador from "./views/creador-sistemas.js";
import * as misSistemas from "./views/mis-sistemas.js";
import * as conexiones from "./views/conexiones.js";
import * as conectar from "./views/conectar.js";
import * as mcp from "./views/mcp.js";
import * as logs from "./views/logs.js";
import * as cuenta from "./views/cuenta.js";
import * as bienvenida from "./views/bienvenida.js";
import * as revision from "./views/revision.js";

const VISTAS = {
  // Canonical EN routes
  home: inicio,
  editor,
  projects: proyectos,
  project: proyecto,
  flows: flujos,
  creator: creador,
  workshop: creador,
  connections: conexiones,
  agents: conexiones,
  connect: conectar,
  mcp,
  tool: herramienta,
  logs,
  account: cuenta,
  welcome: bienvenida,
  "my-systems": misSistemas,
  systems: misSistemas,
  review: revision,
  // Legacy ES aliases
  inicio, proyectos, proyecto, flujos, creador, conexiones, conectar, herramienta, cuenta, bienvenida,
  "mis-sistemas": misSistemas,
  revision,
  taller: creador,
  sistemas: misSistemas,
  agentes: conexiones,
};
const SECCION_DE = {
  home: "inicio",
  editor: "editor",
  projects: "proyectos",
  project: "proyectos",
  proyecto: "proyectos",
  creator: "mis-sistemas",
  workshop: "mis-sistemas",
  creador: "mis-sistemas",
  taller: "mis-sistemas",
  "my-systems": "mis-sistemas",
  systems: "mis-sistemas",
  "mis-sistemas": "mis-sistemas",
  sistemas: "mis-sistemas",
  review: "editor",
  revision: "editor",
  tool: "cuenta",
  herramienta: "cuenta",
  connections: "agentes",
  agents: "agentes",
  conexiones: "agentes",
  agentes: "agentes",
  connect: "conectar",
  conectar: "conectar",
  mcp: "mcp",
  logs: "cuenta",
  flows: "flujos",
  flujos: "flujos",
  account: "cuenta",
  cuenta: "cuenta",
  welcome: "inicio",
  bienvenida: "inicio",
};
const main = document.getElementById("contenido");
function rutaActual() {
  const limpio = location.hash.replace(/^#\/?/, "");
  if (!limpio || limpio.startsWith("t=")) return { vista: "inicio", params: {} };
  const [vista, consulta] = limpio.split("?");
  return { vista: VISTAS[vista] ? vista : "inicio", params: Object.fromEntries(new URLSearchParams(consulta || "")) };
}

export function ir(vista, params) {
  const destino = "#/" + vista + (params ? "?" + new URLSearchParams(params) : "");
  if (location.hash === destino) pintar();
  else location.hash = destino;
}

let turno = 0;
async function pintar() {
  const { vista, params } = rutaActual();
  const propio = ++turno;
  for (const a of document.querySelectorAll("#navegacion a")) {
    a.classList.toggle("activo", a.dataset.seccion === (SECCION_DE[vista] || vista));
    if (a.dataset.seccion === (SECCION_DE[vista] || vista)) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  vaciar(main, cargando());
  try {
    const nodo = await VISTAS[vista].vista(params, { ir, recargar: pintar });
    if (propio === turno) vaciar(main, nodo);
  } catch (e) {
    if (propio === turno) vaciar(main, h("div", { class: "banda mal" }, e.message || String(e)));
  }
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

const CLAVE_LATERAL = "uxyn-lateral-colapsado";

function lateralColapsado() {
  try { return localStorage.getItem(CLAVE_LATERAL) === "1"; } catch { return false; }
}

function aplicarLateral(colapsado) {
  const marco = document.querySelector(".marco");
  const boton = document.getElementById("plegar-lateral");
  if (!marco || !boton) return;
  marco.classList.toggle("lateral-colapsado", colapsado);
  boton.setAttribute("aria-expanded", colapsado ? "false" : "true");
  const etiqueta = colapsado ? t("nav.expand") : t("nav.collapse");
  boton.title = etiqueta;
  boton.setAttribute("aria-label", etiqueta);
  try { localStorage.setItem(CLAVE_LATERAL, colapsado ? "1" : "0"); } catch { /* sin almacenamiento */ }
}

async function arrancar() {
  await initI18n();
  const langSelect = document.getElementById("panel-lang");
  if (langSelect) {
    langSelect.value = getLocale();
    langSelect.addEventListener("change", async () => {
      if (await setLocale(langSelect.value)) pintar();
    });
  }
  for (const a of document.querySelectorAll("#navegacion a")) a.prepend(icono(a.dataset.icono));
  const plegar = document.getElementById("plegar-lateral");
  if (plegar) {
    plegar.replaceChildren(icono("plegar"));
    plegar.addEventListener("click", () => aplicarLateral(!document.querySelector(".marco")?.classList.contains("lateral-colapsado")));
    aplicarLateral(lateralColapsado());
  }
  const cerrar = document.getElementById("cerrar-panel");
  if (cerrar && !cerrar.querySelector("svg")) cerrar.prepend(icono("cerrar"));
  try { localStorage.removeItem("uxyn-avanzado"); } catch { /* sin almacenamiento */ }
  document.getElementById("cerrar-panel").addEventListener("click", async () => {
    const r = await confirmar({ titulo: t("app.close.title"), texto: t("app.close.text"), si: t("common.close") });
    if (r) { await enviar("/api/cerrar").catch(() => {}); mostrarDesconectado("cerrado"); }
  });
  cuandoSeDesconecte(() => mostrarDesconectado("caido"));
  cuandoPierdaSesion(() => mostrarDesconectado("sin_sesion"));
  if (!(await canjearCodigo())) {
    history.replaceState(null, "", location.pathname);
    vaciar(main, h("div", { class: "banda mal" }, t("app.expired_link")));
    return;
  }
  let sesion;
  try {
    sesion = await obtener("/api/sesion");
  } catch (e) {
    vaciar(main, h("div", { class: "banda mal" }, e.message));
    return;
  }
  document.getElementById("desconectado").hidden = true;
  const versionLateral = document.getElementById("version-lateral");
  if (versionLateral) {
    versionLateral.textContent = `v${sesion.version}`;
    versionLateral.title = `uxyngraphar ${sesion.version}`;
  }
  latir(Math.max(5, Math.min(20, Math.floor((sesion.inactividad || 60) / 4))), sesion.version, { versionNueva: avisarVersionNueva });
  window.addEventListener("hashchange", pintar);
  if (VIENE_CON_CODIGO) history.replaceState(null, "", location.pathname + ((sesion.bienvenida || BIENVENIDA_EN_URL) ? "#/bienvenida" : "#/inicio"));
  pintar();
}

// Avisos de pantalla completa. La pestaña sigue latiendo: si el panel vuelve (o se abre de nuevo y la pestaña nueva
// deja su cookie, que vale para todas las del mismo equipo), se recarga sola.
const DISCONNECT_KEYS = {
  cerrado: ["app.disconnect.closed.title", "app.disconnect.closed.text"],
  caido: ["app.disconnect.down.title", "app.disconnect.down.text"],
  sin_sesion: ["app.disconnect.no_session.title", "app.disconnect.no_session.text"],
};

function mostrarDesconectado(motivo = "cerrado") {
  const [titleKey, textKey] = DISCONNECT_KEYS[motivo] || DISCONNECT_KEYS.cerrado;
  const capa = document.getElementById("desconectado");
  const tarjeta = capa.querySelector(".tarjeta");
  vaciar(tarjeta, h("h2", { texto: t(titleKey) }), h("p", { texto: t(textKey) }));
  capa.dataset.motivo = motivo;
  capa.hidden = false;
}

let versionNuevaAvisada = false;
function avisarVersionNueva(activa, actual) {
  if (versionNuevaAvisada) return;
  versionNuevaAvisada = true;
  const banda = h("div", { class: "banda", role: "status", id: "aviso-version-nueva" },
    h("span", { texto: `Se instaló la versión ${activa} de uxyngraphar, pero este panel sigue con la ${actual}. ` }),
    h("button", { type: "button", texto: `Reiniciar el panel con la ${activa}`, onclick: async (ev) => {
      ev.currentTarget.disabled = true;
      ev.currentTarget.textContent = "Reiniciando…";
      await enviar("/api/reiniciar").catch(() => {});
      if (await esperarServidor()) location.reload();
      else mostrarDesconectado("caido");
    } }));
  main.before(banda);
}

window.addEventListener("unhandledrejection", (e) => avisar(e.reason?.message || "Algo salió mal.", "mal"));
arrancar();
