// Workshop state contract (same semantics as the web / guidedState).
// Technical lane: state - what is missing - what to review - next step (one CTA).
// Product cycle: Draft -> On device -> In project -> Market.

import { t } from "../i18n/index.js";

export const NUCLEO = ["sistema.uxyn.json", "readme.uxyn.md", "sistema.uxyn.md", "memorias.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md"];
const CORE_SET = new Set(NUCLEO);

const LABELS = {
  get sin_sistema() { return t("cs.labels.sin_sistema"); },
  get proponiendo() { return t("cs.labels.proponiendo"); },
  get por_revisar() { return t("cs.labels.por_revisar"); },
  get falta_nucleo() { return t("cs.labels.falta_nucleo"); },
  get ajustar() { return t("cs.labels.ajustar"); },
  get listo() { return t("cs.labels.listo"); },
};

/** Visible steps of the life cycle (product lane). */
export const CICLO = [
  { id: "borrador", get etiqueta() { return t("cs.cycle.borrador"); } },
  { id: "equipo", get etiqueta() { return t("cs.cycle.equipo"); } },
  { id: "proyecto", get etiqueta() { return t("cs.cycle.proyecto"); } },
  { id: "mercado", get etiqueta() { return t("cs.cycle.mercado"); } },
];

// Prompts to uxyn shape its behavior; they are product copy keyed per locale.
const promptMarkers = () =>
  t("cs.prompt.markers");

const ORIGIN_IDEA_MAX = 160;

/** Same rule in Home and Workshop from `/api/catalog/pending`. */
export function desdePendientes(p) {
  if (!p) {
    return { errores: [], marcadores: [], siguiente: null, listo: null, valido: null };
  }
  const errores = p.errores || [];
  const marcadores = p.marcadores || [];
  const listo = !!p.listo;
  // No errors or markers -> valid; if there are any, it matches listo (usually false).
  const valido = !errores.length && !marcadores.length ? true : listo;
  return {
    errores,
    marcadores,
    siguiente: p.siguiente || null,
    listo,
    valido,
  };
}

export function armarPromptCompletar(entrada = {}) {
  const errores = entrada.errores || [];
  const marcadores = entrada.marcadores || [];
  const siguiente = (entrada.siguiente || "").trim();
  const coreMarkers = marcadores.some((m) => CORE_SET.has(m.archivo || m.file));
  if (coreMarkers || marcadores.length) return promptMarkers();
  if (errores.length) {
    const list = errores.slice(0, 6).map((e) => `- ${e}`).join("\n");
    return `${t("cs.prompt.errors_intro", { list: list })}\n\n${t("cs.prompt.errors_tail")}`;
  }
  if (siguiente) {
    return t("cs.prompt.next", { siguiente: siguiente });
  }
  return promptMarkers();
}

/**
 * A {{...}} marker in plain language: "Missing in sistema.uxyn.md (line 3): One or two sentences... (7 gaps left)".
 * Previously the raw line with the braces was shown; it said neither the file nor the meaning.
 */
export function describirMarcador(m, total = 1) {
  const archivo = m.archivo || m.file || "";
  const linea = m.linea || m.line;
  const raw = String(m.marcador || m.marker || m.texto || m.text || "").trim();
  const que = raw.replace(/^\{\{\s*|\s*\}\}$/g, "").trim();
  const donde = archivo ? t("cs.gap.where", { file: archivo, line: linea ? t("cs.gap.line", { line: linea }) : "" }) : "";
  const resto = total > 1 ? ` ${t("cs.gap.more", { count: total - 1 })}` : "";
  return `${t("cs.gap.fill")}${donde}${que ? `${t("cs.gap.what")}${que}` : ""}${resto}`;
}

function coreGap({ errores = [], marcadores = [] }) {
  const m = marcadores.find((x) => CORE_SET.has(x.archivo || x.file));
  if (m) return { archivo: m.archivo || m.file, texto: describirMarcador(m, marcadores.length) };
  const err = errores.find((e) => NUCLEO.some((f) => String(e).includes(f))
    || /marcador|nucleo_es|nucleo|SISTEMA|LIMITES|PERMISOS|MEMORIAS|README|sistema\.json/i.test(String(e)));
  if (err) return { archivo: null, texto: String(err) };
  if (marcadores.length) {
    const x = marcadores[0];
    return { archivo: x.archivo || x.file, texto: describirMarcador(x, marcadores.length) };
  }
  if (errores.length) return { archivo: null, texto: String(errores[0]) };
  return null;
}

/** Normalizes the origin (idea + attachments) for the workshop strip. */
export function resumenOrigen(entrada = {}) {
  const rawIdea = String(entrada.idea || "").trim();
  const idea = rawIdea
    ? (rawIdea.length > ORIGIN_IDEA_MAX ? `${rawIdea.slice(0, ORIGIN_IDEA_MAX - 1)}...` : rawIdea)
    : null;
  const adjuntos = (entrada.adjuntos || [])
    .map((a) => (typeof a === "string" ? a : (a?.nombre || "")).trim())
    .filter(Boolean);
  const vacio = !idea && !adjuntos.length;
  let resumen = t("cs.origin.empty");
  if (!vacio) {
    const partes = [];
    if (idea) partes.push(idea);
    if (adjuntos.length) {
      const names = adjuntos.slice(0, 4).join(", ") + (adjuntos.length > 4 ? "..." : "");
      partes.push(adjuntos.length === 1 ? t("cs.origin.one_attachment", { list: names }) : t("cs.origin.attachments", { count: adjuntos.length, list: names }));
    }
    resumen = partes.join(" - ");
  }
  return { idea, adjuntos, vacio, resumen };
}

/** Resolves which step of the product cycle the system is at. */
export function resolverCiclo(entrada = {}) {
  const enProyecto = Array.isArray(entrada.enProyecto) ? entrada.enProyecto.filter(Boolean) : [];
  const enEquipo = !!entrada.enEquipo || enProyecto.length > 0;
  const publicado = !!entrada.publicado;
  let id = "borrador";
  if (publicado) id = "mercado";
  else if (enProyecto.length) id = "proyecto";
  else if (enEquipo) id = "equipo";
  else if (entrada.tieneSistema) id = "borrador";

  const orden = CICLO.map((p) => p.id);
  const idx = orden.indexOf(id);
  const pasos = CICLO.map((p, i) => ({
    ...p,
    activo: p.id === id,
    hecho: i < idx,
  }));

  const siguienteCiclo = id === "borrador" ? t("cs.cycle.next_draft")
    : id === "equipo" ? t("cs.cycle.next_equipo")
      : id === "proyecto" ? t("cs.cycle.next_proyecto")
        : null;

  return { id, etiqueta: CICLO.find((p) => p.id === id)?.etiqueta || t("cs.cycle.borrador"), pasos, siguienteCiclo, enEquipo, enProyecto, publicado };
}

export function resolverEstado(entrada) {
  const estado = resolverEstadoBase(entrada);
  // The next cycle step (install, publish...) only when nothing blocks it: with suggestions to review,
  // uxyn working or a half-done core, it said "Install it into a project" and confused people.
  if (estado.id !== "listo" && estado.id !== "ajustar") estado.ciclo = { ...estado.ciclo, siguienteCiclo: null };
  return estado;
}

function resolverEstadoBase(entrada) {
  const origen = resumenOrigen(entrada.origen || {});
  const ciclo = resolverCiclo({
    tieneSistema: !!entrada.tieneSistema,
    enEquipo: entrada.enEquipo,
    enProyecto: entrada.enProyecto,
    publicado: entrada.publicado,
  });
  const base = {
    enEquipo: ciclo.enEquipo,
    enProyecto: ciclo.enProyecto,
    publicado: ciclo.publicado,
    origen,
    ciclo,
  };

  if (!entrada.tieneSistema) {
    return {
      id: "sin_sistema",
      etiqueta: LABELS.sin_sistema,
      detalle: t("cs.det.sin_sistema"),
      revisar: null,
      cta: t("cs.cta.crear"),
      accion: "crear",
      archivo: null,
      ...base,
    };
  }
  if (entrada.proponiendo) {
    return {
      id: "proponiendo",
      etiqueta: LABELS.proponiendo,
      detalle: t("cs.det.proponiendo"),
      revisar: null,
      cta: null,
      accion: "ninguna",
      archivo: null,
      ...base,
    };
  }
  const n = entrada.propuestas || 0;
  if (n > 0) {
    return {
      id: "por_revisar",
      etiqueta: LABELS.por_revisar,
      detalle: n === 1 ? t("cs.det.propuestas_one") : t("cs.det.propuestas", { count: n }),
      revisar: t("cs.revisar.propuestas"),
      cta: n === 1 ? t("cs.cta.revisar_one") : t("cs.cta.revisar", { count: n }),
      accion: "revisar",
      archivo: null,
      ...base,
    };
  }
  const hueco = coreGap(entrada);
  const hayNucleo = (entrada.errores || []).length
    || (entrada.marcadores || []).some((m) => CORE_SET.has(m.archivo || m.file))
    || entrada.valido === false;
  if (hayNucleo || (hueco && entrada.valido !== true)) {
    return {
      ...base,
      id: "falta_nucleo",
      etiqueta: LABELS.falta_nucleo,
      detalle: hueco?.texto || entrada.siguiente || t("cs.det.falta"),
      revisar: hueco?.archivo ? t("cs.revisar.abrir", { file: hueco.archivo }) : t("cs.revisar.completar"),
      cta: t("cs.cta.completar"),
      accion: "completar",
      archivo: hueco?.archivo || null,
    };
  }
  if (entrada.valido === true && entrada.listo === true && entrada.alDia !== false) {
    return {
      id: "listo",
      etiqueta: LABELS.listo,
      detalle: entrada.siguiente || t("cs.det.listo"),
      revisar: null,
      cta: t("cs.cta.abrir_salida"),
      accion: "abrir_salida",
      archivo: null,
      ...base,
    };
  }
  if (entrada.alDia === false || entrada.valido == null) {
    return {
      id: "ajustar",
      etiqueta: t("cs.labels.validar"),
      detalle: entrada.alDia === false ? t("cs.det.cambios") : t("cs.det.sin_validar"),
      revisar: null,
      cta: t("cs.labels.validar"),
      accion: "validar",
      archivo: null,
      ...base,
    };
  }
  return {
    id: "ajustar",
    etiqueta: LABELS.ajustar,
    detalle: entrada.siguiente || t("cs.det.ajustar"),
    revisar: null,
    cta: t("cs.cta.completar"),
    accion: "completar",
    archivo: null,
    ...base,
  };
}

/** sessionStorage key to remember a system's idea/attachments. */
export function claveOrigen(id) {
  return `uxyn-taller-origen:${id || "_nuevo"}`;
}

export function guardarOrigen(id, origen) {
  try {
    sessionStorage.setItem(claveOrigen(id), JSON.stringify({
      idea: String(origen?.idea || "").slice(0, 4000),
      adjuntos: (origen?.adjuntos || []).map((a) => (typeof a === "string" ? a : a?.nombre || "")).filter(Boolean).slice(0, 40),
      nombre: String(origen?.nombre || "").slice(0, 120),
    }));
  } catch { /* no storage */ }
}

export function leerOrigen(id) {
  try {
    const raw = sessionStorage.getItem(claveOrigen(id));
    if (!raw) return { idea: "", adjuntos: [], nombre: "" };
    const d = JSON.parse(raw);
    return { idea: d.idea || "", adjuntos: d.adjuntos || [], nombre: d.nombre || "" };
  } catch {
    return { idea: "", adjuntos: [], nombre: "" };
  }
}

export function moverOrigen(desde, hacia) {
  if (!hacia || desde === hacia) return;
  const o = leerOrigen(desde);
  if (!o.idea && !(o.adjuntos || []).length) return;
  guardarOrigen(hacia, o);
  try { sessionStorage.removeItem(claveOrigen(desde)); } catch { /* */ }
}
