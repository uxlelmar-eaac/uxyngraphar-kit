import { h, badge } from "../ui.js";
import { describirMarcador, desdePendientes } from "./creator-state.js";
import { t } from "../i18n/index.js";

// Zonas/paso ids are data (localStorage contract and URLs); only the labels translate.
export const CLAVE = "uxyn-taller-zonas-v2";

export const CLAVE_ARCHIVADOS = "uxyn-taller-mostrar-archivados";

export const ZONAS = [
  ["sistema", "csw.zone.system"],
  ["agente", "csw.zone.agent"],
];

export function leerZonas() {
  const defecto = { sistema: true, agente: true };
  try {
    const guardado = JSON.parse(localStorage.getItem(CLAVE) || "{}");
    return { ...defecto, ...guardado, sistema: true };
  } catch {
    return defecto;
  }
}

export function guardarZonas(zonas) {
  try { localStorage.setItem(CLAVE, JSON.stringify(zonas)); } catch { /* no storage */ }
}

export const ARCHIVOS_PROPOSITO = ["sistema.uxyn.json", "readme.uxyn.md"];

export const ARCHIVOS_REGLAS = ["sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md"];

export const REGLA_PERMISOS = () => t("csw.rules_permissions");

// File roles resolve through t() on every read (getters) so a language switch repaints without reloading.
export const ROL_ARCHIVO = {
  get "sistema.uxyn.json"() { return t("csw.role.manifest"); },
  get "readme.uxyn.md"() { return t("csw.role.readme"); },
  get "sistema.uxyn.md"() { return t("csw.role.system"); },
  get "limites.uxyn.md"() { return t("csw.role.limits"); },
  get "permisos.uxyn.md"() { return t("csw.role.permissions"); },
  get "memorias.uxyn.md"() { return t("csw.role.memories"); },
};

export const PASOS = [
  {
    id: "proposito", get titulo() { return t("csw.step.proposito"); }, get lema() { return t("csw.step.proposito_lema"); },
    get guia() { return t("csw.step.proposito_guia"); },
    get pedido() { return t("csw.step.proposito_pedido"); },
  },
  {
    id: "reglas", get titulo() { return t("csw.step.reglas"); }, get lema() { return t("csw.step.reglas_lema"); },
    get guia() { return t("csw.step.reglas_guia"); },
    get pedido() { return t("csw.step.reglas_pedido", { permisos: REGLA_PERMISOS() }); },
  },
  {
    id: "piezas", get titulo() { return t("csw.step.piezas"); }, get lema() { return t("csw.step.piezas_lema"); },
    get guia() { return t("csw.step.piezas_guia"); },
    get pedido() { return t("csw.step.piezas_pedido"); },
  },
  {
    id: "probar", get titulo() { return t("csw.step.probar"); }, get lema() { return t("csw.step.probar_lema"); },
    get guia() { return t("csw.step.probar_guia"); },
    get pedido() { return t("cai.review_prompt"); },
  },
  {
    id: "entregar", get titulo() { return t("csw.step.entregar"); }, get lema() { return t("csw.step.entregar_lema"); },
    get guia() { return t("csw.step.entregar_guia"); },
    pedido: null,
  },
];

export const PASO = Object.fromEntries(PASOS.map((p) => [p.id, p]));

export function pasoDeArchivo(rel) {
  if (ARCHIVOS_PROPOSITO.includes(rel)) return "proposito";
  if (ARCHIVOS_REGLAS.includes(rel)) return "reglas";
  return "piezas";
}

export function archivoDeError(texto) {
  const t = String(texto).replace(/^nomenclatura:\s*/, "");
  const ruta = (t.match(/^([\w./<>-]+\.(?:json|md|py)):/) || [])[1];
  if (ruta) return ruta;
  // Matches the validator's own Spanish error words (activación, título...) — a server-message contract.
  if (/^(activaci[oó]n|t[ií]tulo|id\b|alcance|familia|permisos|descripci[oó]n|versi[oó]n|editor)/i.test(t)) return "sistema.uxyn.json";
  return null;
}

export function resolverPasos({ pendientes = null, propuestas = 0, enProyecto = [], publicado = false } = {}) {
  const p = desdePendientes(pendientes);
  const porPaso = Object.fromEntries(PASOS.map((x) => [x.id, { hecho: false, huecos: 0, problemas: [], archivos: new Map() }]));
  for (const m of p.marcadores) {
    const rel = m.archivo || m.file || "";
    const paso = porPaso[pasoDeArchivo(rel)];
    paso.huecos += 1;
    const previo = paso.archivos.get(rel);
    if (previo) previo.huecos += 1;
    else paso.archivos.set(rel, { huecos: 1, linea: m.linea || m.line || null, texto: describirMarcador(m) });
  }
  for (const e of p.errores) {
    const texto = String(e);
    if (/marcadores sin rellenar/.test(texto)) continue;   // already counted as gaps
    const rel = archivoDeError(texto);
    const destino = rel ? porPaso[pasoDeArchivo(rel)] : porPaso.probar;
    destino.problemas.push({ rel: rel || null, texto });
    if (rel && !destino.archivos.has(rel)) destino.archivos.set(rel, { huecos: 0, linea: null, texto });
  }
  for (const id of ["proposito", "reglas", "piezas"]) {
    porPaso[id].hecho = pendientes != null && !porPaso[id].huecos && !porPaso[id].problemas.length;
  }
  porPaso.probar.hecho = pendientes != null && p.listo === true && !p.errores.length && !propuestas;
  porPaso.entregar.hecho = (enProyecto || []).length > 0 || !!publicado;
  const recomendado = ["proposito", "reglas", "piezas", "probar"].find((id) => !porPaso[id].hecho) || "entregar";
  return { pasos: porPaso, recomendado, siguiente: p.siguiente };
}

export function textoEstadoPaso(id, e) {
  if (e.hecho) return id === "entregar" ? t("csw.state.delivered") : t("cs.labels.listo");
  if (id === "probar") return e.problemas.length ? t("csw.state.to_fix", { count: e.problemas.length }) : t("csw.state.to_validate");
  if (id === "entregar") return t("csw.state.whenever");
  const n = e.huecos + e.problemas.length;
  return n === 1 ? t("csw.state.one_gap") : t("csw.state.gaps", { count: n });
}

export function insigniasDonde({ enEquipo, enProyecto, publicado, enWeb }) {
  const nodos = [];
  if (enEquipo) nodos.push(badge(t("ai.on_device"), "bien"));
  if (enWeb) nodos.push(badge(t("csw.on_web"), "acento"));
  if ((enProyecto || []).length) nodos.push(badge(t("my_systems.card.installed_in", { count: enProyecto.length === 1 ? enProyecto[0] : enProyecto.length }), "bien"));
  if (publicado) nodos.push(badge(t("home.badge.market"), "acento"));
  return nodos.length ? h("span", { class: "fila insignias-donde" }, nodos) : null;
}
