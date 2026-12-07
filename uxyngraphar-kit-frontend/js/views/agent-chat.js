// uxyn chat pieces (the Creator's agent), the same as on the web: safely formatted text, steps with human
// labels, a "working..." indicator with live progress and a footer with time and copy.

import { obtener } from "../api.js";
import { h, clear, icon, button } from "../ui.js";
import { record } from "../log.js";
import { getLocale, t } from "../i18n/index.js";

/** The server (or kit) says there is no AI to work with: no key in the account nor platform. */
export const RE_SIN_IA = /a[ñn]ade una clave de ia|sin (ninguna )?clave de ia|no hay ninguna ia/i;

/**
 * What to do when an AI is missing, with concrete options (null if it is another error). It buys and stores
 * nothing: it only explains where to add a key and which local options the kit supports.
 */
export function ayudaSinIA(mensaje, codigo = "", { breve = false } = {}) {
  if (codigo !== "uxyn_sin_ia" && !RE_SIN_IA.test(String(mensaje || ""))) return null;
  // When creating, uxyn always uses the account AI: only the key fits (local models work in the system chat).
  if (breve) {
    return h("div", { class: "banda aviso", role: "note", "data-ayuda": "sin-ia" },
      h("b", { text: t("ac.need_ai_create") }), " ",
      t("ac.need_ai_create_text"));
  }
  const item = (titulo, texto) => h("li", {}, h("b", { text: titulo }), " ", texto);
  return h("div", { class: "pila banda aviso", role: "note", "data-ayuda": "sin-ia" },
    h("b", { text: t("ac.need_ai_title") }),
    h("ul", {},
      item(t("ac.opt_key_title"), t("ac.opt_key_text")),
      item(t("ac.opt_local_title"), t("ac.opt_local_text")),
      item(t("ac.opt_sub_title"), t("ac.opt_sub_text"))),
    h("p", {},
      t("ac.pick_and_retry_prefix"),
      h("a", { href: "#/conexiones", text: t("nav.agents").replace("Agentes", "Conexiones") }), "."));
}

/** "Complete the system": the same request as the web (uxyngraphar-frontend, creator.fillPrompt).
 * Kept verbatim in Spanish: it is a prompt contract shared with the web, not UI copy. */
export const PEDIDO_COMPLETAR = "Completa el sistema entero: primero el núcleo (sistema.uxyn.md, limites.uxyn.md, permisos.uxyn.md, memorias.uxyn.md, readme.uxyn.md y sistema.uxyn.json) y después el resto del esqueleto (proceso/, skills/, HERRAMIENTAS.md, prompts/, config/, plantillas/, referencia/, ejemplos/, pruebas/ y CHANGELOG.md). Sustituye todos los marcadores {{…}} con gobernanza concreta para agentes de IA, crea las piezas que falten y déjalo como sugerencia en «Por revisar». En sistema.uxyn.json, permisos.acciones.agente y solo_persona son listas de «scripts/….py [subcomando]» (o []); sin texto libre.";

const TIPOS_CAMBIO = { nuevo: ["mas", "ac.new"], cambiado: ["editar", "ac.changed"], borrado: ["basura", "ac.deleted"] };

/**
 * Summary of the files a turn's proposals touch (uxyn contract 2: acciones[].cambios).
 * A path appearing in several proposals adds up. Returns {archivos: [{ruta, tipo, mas, menos}], mas, menos}.
 */
export function resumenCambios(acciones) {
  const porRuta = new Map();
  for (const a of acciones || []) {
    for (const c of Array.isArray(a?.cambios) ? a.cambios : []) {
      if (!c || typeof c.ruta !== "string") continue;
      const tipo = TIPOS_CAMBIO[c.tipo] ? c.tipo : "cambiado";
      const previo = porRuta.get(c.ruta);
      const mas = Number(c.mas) || 0;
      const menos = Number(c.menos) || 0;
      porRuta.set(c.ruta, previo ? { ...previo, tipo, mas: previo.mas + mas, menos: previo.menos + menos } : { ruta: c.ruta, tipo, mas, menos });
    }
  }
  const archivos = [...porRuta.values()];
  return { archivos, mas: archivos.reduce((s, c) => s + c.mas, 0), menos: archivos.reduce((s, c) => s + c.menos, 0) };
}

/** Paths the turn's proposals would delete (the person's files: nothing is deleted without their consent). */
export function archivosQueBorra(acciones) {
  return resumenCambios(acciones).archivos.filter((c) => c.tipo === "borrado").map((c) => c.ruta);
}

/** Red warning on the card when a proposal deletes files. */
export function avisoBorrado(rutas) {
  const lista = rutas.slice(0, 5).join(", ") + (rutas.length > 5 ? t("ac.and_more", { count: rutas.length - 5 }) : "");
  return t("ac.deletes_warning", { list: lista });
}

/** Card with the files uxyn proposes to change (+/-) and the button to review them; null if there are no changes. */
export function cambiosAgente(acciones, alRevisar = null) {
  const { archivos, mas, menos } = resumenCambios(acciones);
  if (!archivos.length) return null;
  const titulo = t("ac.files_to_review", { count: archivos.length });
  const borra = archivosQueBorra(acciones);
  return h("div", { class: `tarjeta-cambios${borra.length ? " borra-archivos" : ""}`, "data-cambios": String(archivos.length) },
    borra.length ? h("p", { class: "aviso-borrado", role: "alert", text: avisoBorrado(borra) }) : null,
    h("div", { class: "fila separada" },
      h("b", { text: titulo }),
      h("span", { class: "totales-cambios" }, h("span", { class: "cambio-mas", text: `+${mas}` }), " ", h("span", { class: "cambio-menos", text: `\u2212${menos}` }))),
    h("ul", { class: "lista-cambios", "aria-label": t("ac.changing_files_aria") },
      archivos.map((c) => h("li", { class: `cambio-${c.tipo}` },
        h("span", { class: "icono-cambio", "aria-hidden": "true" }, icon(TIPOS_CAMBIO[c.tipo][0])),
        h("code", { text: c.ruta, title: c.ruta }),
        h("span", { class: "tipo-cambio", text: t(TIPOS_CAMBIO[c.tipo][1]) }),
        h("span", { class: "cambio-mas", text: `+${c.mas}` }),
        h("span", { class: "cambio-menos", text: `\u2212${c.menos}` })))),
    alRevisar ? h("div", { class: "fila" }, button(t("ac.review_accept"), alRevisar, { class: "pequeno primario", icono: "check" })) : null);
}

/** What uxyn can do (GET info -> capabilities), folded under the greeting. */
export function capacidadesAgente(info) {
  const lista = Array.isArray(info?.capacidades) ? info.capacidades.filter((c) => c && c.nombre) : [];
  if (!lista.length) return null;
  return h("details", { class: "capacidades-agente" },
    h("summary", { text: t("ac.can_do") }),
    h("ul", {}, lista.map((c) => h("li", {}, h("code", { text: c.nombre }), " ", c.descripcion || ""))));
}

/** How often the progress is polled while the agent works (same as the web). */
export const SONDEO_MS = 900;

/** Identifier to follow the progress of a turn. */
export function nuevoIdProgreso() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `t-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

/** Bold (**x**) and code (`x`) of one line as nodes (never model HTML). */
function enLinea(linea) {
  const salida = [];
  const patron = /\*\*([^*]+)\*\*|`([^`]+)`/g;
  let ultimo = 0;
  let m;
  while ((m = patron.exec(linea))) {
    if (m.index > ultimo) salida.push(linea.slice(ultimo, m.index));
    salida.push(m[1] !== undefined ? h("strong", { text: m[1] }) : h("code", { text: m[2] }));
    ultimo = m.index + m[0].length;
  }
  if (ultimo < linea.length) salida.push(linea.slice(ultimo));
  return salida;
}

const VINETA = /^\s*[-*•]\s+/;
const NUMERO = /^\s*\d+[.)]\s+/;

/** Agent text with a safe subset of Markdown: paragraphs, lists, **bold** and `code`. */
export function textoAgente(texto) {
  const bloques = [];
  const lineas = String(texto || "").replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  while (i < lineas.length) {
    if (!lineas[i].trim()) { i++; continue; }
    const tipo = VINETA.test(lineas[i]) ? "ul" : NUMERO.test(lineas[i]) ? "ol" : null;
    if (tipo) {
      const marca = tipo === "ul" ? VINETA : NUMERO;
      const items = [];
      while (i < lineas.length && marca.test(lineas[i])) items.push(h("li", {}, enLinea(lineas[i++].replace(marca, ""))));
      bloques.push(h(tipo, {}, items));
      continue;
    }
    const parrafo = [];
    while (i < lineas.length && lineas[i].trim() && !VINETA.test(lineas[i]) && !NUMERO.test(lineas[i])) parrafo.push(lineas[i++]);
    bloques.push(h("p", {}, parrafo.map((l, j) => [j ? h("br", {}) : null, enLinea(l)])));
  }
  return h("div", { class: "texto-agente" }, bloques);
}

const ESTADOS = { running: "ac.state.running", ok: "ac.state.ok", failed: "ac.state.failed" };

/** Agent steps: [{etiqueta, estado: running|ok|failed}]. */
export function pasosAgente(pasos) {
  if (!pasos?.length) return null;
  return h("ul", { class: "pasos-agente", "aria-label": t("ac.steps_aria") },
    pasos.map((p) => h("li", { class: `paso-${p.estado}` },
      p.estado === "running" ? h("span", { class: "giro chico", "aria-hidden": "true" }) : icon(p.estado === "ok" ? "check" : "cerrar"),
      h("span", { text: p.etiqueta || p.herramienta }),
      h("span", { class: "solo-lector", text: t(ESTADOS[p.estado]) || "" }))));
}

/** A response's saved actions as finished steps. */
export const pasosDeAcciones = (acciones) =>
  (acciones || []).map((a) => ({ herramienta: a.herramienta, etiqueta: a.etiqueta || a.resumen, estado: a.ok ? "ok" : "failed" }));

/** Time and copy button under an agent response. */
export function pieMensaje(texto, fecha = new Date()) {
  const copiar = h("button", { type: "button", class: "copiar-mensaje", title: t("ac.copy_reply"), "aria-label": t("ac.copy_reply") }, icon("copiar"));
  copiar.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(texto);
      copiar.setAttribute("aria-label", t("mcp.copied"));
      copiar.title = t("mcp.copied");
      clear(copiar, icon("check"));
      setTimeout(() => { copiar.setAttribute("aria-label", t("ac.copy_reply")); copiar.title = t("ac.copy_reply"); clear(copiar, icon("copiar")); }, 1800);
    } catch { /* no clipboard */ }
  });
  const hora = fecha instanceof Date && !Number.isNaN(fecha.getTime())
    ? h("time", { datetime: fecha.toISOString(), text: fecha.toLocaleTimeString(getLocale(), { hour: "2-digit", minute: "2-digit" }) }) : null;
  return h("div", { class: "pie-mensaje" }, hora, texto ? copiar : null);
}

/** Agent response: avatar, formatted text, done steps, extras (buttons) and footer. */
export function mensajeAgente(texto, { acciones = [], extra = [], fecha, error = false, quien = "uxyn", alRevisar = null } = {}) {
  return h("div", { class: "mensaje-agente" },
    h("span", { class: "avatar-agente", "aria-hidden": "true" }, icon("creador")),
    h("div", { class: `mensaje ia${error ? " error" : ""}` },
      h("span", { class: "quien", text: quien }),
      error ? h("p", { role: "alert", text: texto }) : textoAgente(texto),
      pasosAgente(pasosDeAcciones(acciones)),
      error ? null : cambiosAgente(acciones, alRevisar),
      extra,
      error ? null : pieMensaje(texto, fecha ? new Date(fecha) : new Date())));
}

/**
 * "The assistant is working..." with live steps: polls the turn's progress while waiting for the response.
 * `seguir(id)` starts polling; `parar()` stops it and removes the node.
 */
export function trabajando({ pista = "" } = {}) {
  const etiqueta = h("b", { text: t("ac.thinking") });
  const pasos = h("div", {});
  const nodo = h("div", { class: "mensaje-agente trabajando", role: "status", "aria-live": "polite", "aria-busy": "true" },
    h("span", { class: "avatar-agente", "aria-hidden": "true" }, icon("creador")),
    h("div", { class: "mensaje ia" },
      h("p", { class: "fila" }, etiqueta, h("span", { class: "puntos", "aria-hidden": "true" }, h("span", {}), h("span", {}), h("span", {}))),
      pista ? h("p", { class: "tenue", text: pista }) : null,
      pasos));
  let temporizador = null;
  let actual = null;
  let ultimoPaso = "";
  function pintar(p) {
    etiqueta.textContent = p?.fase === "cerrando" ? t("ac.summarizing") : p?.pasos?.length ? t("ac.working") : t("ac.thinking");
    const lista = p?.pasos || [];
    clear(pasos, pasosAgente(lista));
    const marca = lista.map((s) => `${s.etiqueta || s.herramienta}:${s.estado}`).join("|");
    if (marca && marca !== ultimoPaso) {
      ultimoPaso = marca;
      const ultimo = lista[lista.length - 1];
      if (ultimo) {
        record({
          nivel: ultimo.estado === "failed" ? "error" : "info",
          origen: "agente",
          titulo: t("ac.log.step", { step: ultimo.etiqueta || ultimo.herramienta || t("ac.log.action") }),
          detalle: ultimo.estado || "",
        });
      }
    }
  }
  return {
    nodo,
    seguir(id) {
      actual = id;
      pintar(null);
      clearInterval(temporizador);
      temporizador = setInterval(async () => {
        try {
          const p = await obtener("/api/agent/progress", { id });
          if (actual === id) pintar(p);
        } catch { /* no progress: the steps are just not shown */ }
      }, SONDEO_MS);
    },
    parar() {
      actual = null;
      clearInterval(temporizador);
      nodo.remove();
    },
  };
}
