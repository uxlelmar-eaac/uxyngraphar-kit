// Create a system with the agent (same as the web Creator): the person describes their idea and/or attaches text
// files; the agent creates the draft and leaves the content as proposals. The panel brings it to this device.

import { enviar, obtener } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { record } from "../log.js";
import { ayudaSinIA, mensajeAgente, nuevoIdProgreso, trabajando } from "./agent-chat.js";
import { agruparAdjuntos, describirAdjuntos, leerAdjuntos, leerZip, prioridad } from "./creator-home.attachments.js";
import { t } from "../i18n/index.js";

export const MAX_ADJUNTOS = 80;
export const MAX_CARACTERES_ADJUNTO = 100_000;
export const MAX_CARACTERES_ADJUNTOS = 200_000;

const TRASH_FOLDERS = new Set([".git", ".hg", ".svn", "node_modules", "__MACOSX", "__pycache__", ".venv", "venv",
  ".idea", ".vscode", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".next", ".cache"]);
const TRASH_FILES = /(?:^|\/)(?:\.DS_Store|Thumbs\.db|desktop\.ini|\._[^/]*|[^/]*~|[^/]*\.(?:swp|pyc|pyo))$/i;

/** Is this path ignored? (.git, node_modules, OS junk). Same as the web and the server. */
export function esBasura(ruta) {
  return String(ruta).split("/").some((p) => TRASH_FOLDERS.has(p)) || TRASH_FILES.test(ruta);
}

// Prompts to uxyn: product copy keyed per locale (no Python parity test for these).
export const PREFIJO_CREAR_KEY = "ch.prefix_create";
export const PREFIJO_CREAR = t("ch.prefix_create");
export const DESDE_ARCHIVOS = t("ch.from_files");
/** Message for uxyn after importing the attachments losslessly (kit 1.6.0): the material is already in the draft. */
export function prefijoImportado(id, modo) {
  return t("ch.prefix_imported", { id: id, modo: modo === "adaptar" ? t("ch.imported_adapt") : t("ch.imported_new") });
}
export const EJEMPLOS = [
  ["ch.example.review", "ch.example.review_text"],
  ["ch.example.support", "ch.example.support_text"],
  ["ch.example.publish", "ch.example.publish_text"],
];

export const estricto = new TextDecoder("utf-8", { fatal: true });


/** Reading order of interest for the agent: documents, configuration, code, the rest (same as the web). */


/** Reads a .zip in the browser: { archivos: [{ ruta, datos }], ignorados } without unpacking .git or node_modules. */

/**
 * Reads chosen files (loose, a folder or inside a .zip) as text attachments, within the limits.
 * Returns { added, rechazados: [{ nombre, motivo }], ignorados, zips: [{ nombre, tomados, total }] }.
 */

/** Plain-language summary of what was taken and what was left out (same text as the web). */

/** Groups the attachments for display: those of one .zip or folder go together. [{ clave, archivos }] */

/**
 * Box to write to the agent (same as the web): text, attached files (loose, a folder or a .zip, also by
 * dragging) and the main button on the right. Ctrl+Enter presses that button.
 * Returns { nodo, textarea, adjuntos(), vaciar(), ponerAccion(boton) }.
 */
export function cajaAgente({ etiqueta, placeholder = "", filas = 4, textarea, ocultarEtiqueta = true } = {}) {
  let adjuntos = [];
  let accion = null;
  const area = textarea || h("textarea", { rows: filas, maxlength: 6000 });
  area.classList.add("caja-agente-texto");
  if (placeholder) area.placeholder = placeholder;
  area.setAttribute("aria-label", etiqueta);
  const titulo = h("span", { class: ocultarEtiqueta ? "solo-lector" : "caja-agente-etiqueta", text: etiqueta });
  const lista = h("ul", { class: "chips", "aria-label": t("ch.attachments_aria"), hidden: true });
  const meta = h("span", { class: "caja-agente-meta", text: t("ch.drag_hint") });
  const nota = h("p", { class: "caja-agente-nota", role: "status", hidden: true });
  const archivos = h("input", { type: "file", multiple: true, hidden: true });
  const carpeta = h("input", { type: "file", multiple: true, hidden: true, webkitdirectory: "" });
  const hueco = h("span", { class: "caja-agente-accion" });
  const caja = h("div", { class: "caja-agente" });

  function pintar() {
    clear(lista, agruparAdjuntos(adjuntos).map((g) => h("li", { class: "chip", title: g.archivos.map((a) => a.nombre).join("\n") },
      h("span", { class: "chip-nombre", text: g.archivos.length > 1 || g.clave !== g.archivos[0].nombre ? t("ch.chip_count", { clave: g.clave, count: g.archivos.length }) : g.clave }),
      h("button", { type: "button", class: "chip-quitar", "aria-label": t("ch.remove_aria", { clave: g.clave }), title: t("agents.remove"),
        onclick: () => { adjuntos = adjuntos.filter((x) => !g.archivos.includes(x)); pintar(); } }, icon("cerrar")))),
    agruparAdjuntos(adjuntos).length > 1 ? h("li", {}, h("button", { type: "button", class: "enlace", text: t("ch.remove_all"), onclick: () => { adjuntos = []; nota.hidden = true; pintar(); } })) : null);
    lista.hidden = !adjuntos.length;
    const caracteres = adjuntos.reduce((n, a) => n + a.contenido.length, 0);
    meta.textContent = adjuntos.length
      ? t("ch.meta_count", { count: adjuntos.length, kb: Math.ceil(caracteres / 1000) })
      : t("ch.drag_hint");
  }
  async function add(elegidos) {
    const lista = Array.from(elegidos || []);
    if (!lista.length) return;
    meta.textContent = t("ch.reading");
    try {
      const r = await leerAdjuntos(lista, adjuntos);
      adjuntos = [...adjuntos, ...r.added];
      const texto = describirAdjuntos(r);
      nota.textContent = texto;
      nota.hidden = !texto;
    } catch (e) {
      nota.textContent = t("ch.read_failed", { error: e.message || e });
      nota.hidden = false;
    }
    pintar();
  }
  for (const entrada of [archivos, carpeta]) entrada.addEventListener("change", async () => { await add(entrada.files); entrada.value = ""; });
  caja.addEventListener("dragover", (e) => { e.preventDefault(); caja.classList.add("encima"); });
  caja.addEventListener("dragleave", () => caja.classList.remove("encima"));
  caja.addEventListener("drop", (e) => { e.preventDefault(); caja.classList.remove("encima"); add(e.dataTransfer.files); });
  area.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && accion) { e.preventDefault(); accion.click(); } });
  const pastilla = (texto, ic, titulo, alPulsar) => h("button", { type: "button", class: "pastilla", title: titulo, onclick: alPulsar }, icon(ic), h("span", { text: texto }));
  caja.append(area, lista,
    h("div", { class: "caja-agente-barra" },
      pastilla(t("ch.pill_files"), "subir", t("ch.pill_files_tip"), () => archivos.click()),
      pastilla(t("ch.pill_folder"), "carpeta", t("ch.pill_folder_tip"), () => carpeta.click()),
      meta, h("span", { class: "espacio" }), hueco),
    archivos, carpeta);
  pintar();
  return {
    nodo: h("div", { class: "pila caja-agente-envoltorio" }, h("label", { class: "pila" }, titulo), caja, nota),
    textarea: area,
    adjuntos: () => adjuntos,
    vaciar: () => { adjuntos = []; nota.hidden = true; pintar(); },
    ponerAccion: (b) => { accion = b; clear(hueco, b); },
    ponerEtiqueta: (x) => { titulo.textContent = x; area.setAttribute("aria-label", x); },
  };
}

/**
 * "Create a system with the agent". `alCrear(id, respuesta)` runs when the agent has created the system and the
 * panel has brought it. If the agent asks something, the conversation continues here. With `conBoton: false` `crear()` triggers it.
 */
export function inicioConAgente({ alCrear, alAntesDeCrear = null, alDespuesDeCrear = null, conBoton = true, cabecera = true } = {}) {
  let conversacion = null;
  const respuestas = h("div", { class: "pila conversacion", role: "log", "aria-live": "polite", hidden: true });
  const caja = cajaAgente({ etiqueta: t("ch.your_idea"), placeholder: t("ch.your_idea_placeholder") });
  const idea = caja.textarea;
  const ejemplos = h("div", { class: "fila ejemplos", role: "group", "aria-label": t("ch.try_aria") },
    h("span", { class: "tenue", text: t("ch.try") }),
    EJEMPLOS.map(([key, textKey]) => h("button", { type: "button", class: "ejemplo", text: t(key), title: t(textKey), onclick: () => { idea.value = t(textKey); idea.focus(); } })));
  const zonaEspera = h("div", {});
  const avisoIA = h("div", { class: "aviso-sin-ia" });
  let fallo = null;
  let importado = null;

  async function crear() {
    const texto = idea.value.trim();
    const archivos = caja.adjuntos();
    if (texto.length < 10 && !archivos.length) {
      notify(t("ch.need_idea"), "mal");
      return false;
    }
    if (alAntesDeCrear) await alAntesDeCrear({ idea: texto, adjuntos: archivos.map((a) => a.nombre) });
    let mensaje = texto || DESDE_ARCHIVOS;
    if (fallo) { fallo.remove(); fallo = null; }
    // With files, they are first imported LOSSLESSLY (byte by byte, into this device's catalog); uxyn works on the
    // imported system instead of rewriting the material from the chat.
    if (!conversacion && archivos.length && !importado) {
      try {
        importado = await enviar("/api/catalog/import", {
          archivos: archivos.map((a) => ({ ruta: a.nombre, contenido: a.contenido })), aplicar: true, modo: "auto",
        });
      } catch (e) {
        record({ nivel: "error", origen: "creador", titulo: t("ch.log.import_failed"), detalle: e.message || String(e) });
        notify(t("ch.import_failed", { error: e.message || e }), "mal");
        return false;
      }
      const pres = importado.preservacion || {};
      record({ nivel: "info", origen: "creador", titulo: t("ch.log.imported", { id: importado.id }), datos: { modo: importado.modo, preservacion: pres.resumen } });
      zonaEspera.before(mensajeAgente(`${t("ch.imported_msg", { id: importado.id, resumen: pres.resumen || t("ch.imported_plain") })} `
        + (importado.modo === "adaptar" ? t("ch.imported_adapt_msg") : t("ch.imported_new_msg"))));
    }
    if (importado && !conversacion) mensaje = `${prefijoImportado(importado.id, importado.modo)}\n\n${texto}`.trim();
    record({
      nivel: "info", origen: "agente", titulo: conversacion ? t("ch.log.turn_follow") : t("ch.log.turn_create"),
      datos: { adjuntos: archivos.length, charsIdea: mensaje.length, conversacion },
    });
    const espera = trabajando({ pista: t("ch.working_hint") });
    const progreso = nuevoIdProgreso();
    zonaEspera.append(espera.nodo);
    espera.seguir(progreso);
    try {
      let r;
      try {
        r = importado
          ? await enviar("/api/agent/turn", { mensaje, conversacion, id: importado.id, progreso })
          : await enviar("/api/agent/turn", { mensaje: conversacion ? mensaje : `${PREFIJO_CREAR}\n\n${mensaje}`, conversacion, adjuntos: archivos, progreso });
      } catch (e) {
        record({ nivel: "error", origen: "agente", titulo: t("ch.log.turn_create_failed"), detalle: e.message || String(e) });
        if (importado && alCrear) {
          // The material is already safe in the catalog: it opens even if uxyn could not continue.
          notify(t("ch.turn_failed_imported", { id: importado.id, error: e.message || e }), "mal");
          await alCrear(importado.id, { importado });
          return importado.id;
        }
        // The text and attachments stay in the box: "Retry" repeats the same submission.
        fallo = mensajeAgente(e.message || String(e), { error: true, extra: [ayudaSinIA(e.message, e.codigo), e.codigo === "uxyn_sin_ia" ? null : h("div", { class: "fila" }, button(t("common.retry"), crear, { class: "pequeno", icono: "deshacer" }))] });
        zonaEspera.after(fallo);
        return false;
      }
      conversacion = r.conversacion;
      if (r.borrador) {
        if (r.error_al_traer || r.conflicto_al_traer) {
          record({
            nivel: "error", origen: "creador",
            titulo: t("ch.log.bring_failed", { slug: r.borrador }),
            detalle: r.error_al_traer || "conflicto al traer",
            datos: { borrador: r.borrador, traido: r.traido, conversacion: r.conversacion },
          });
          notify(t("ch.bring_failed", { error: r.error_al_traer || t("ch.changed_here") }), "mal");
        } else {
          record({
            nivel: "info", origen: "creador",
            titulo: t("ch.log.brought", { id: r.traido || r.borrador }),
            datos: { borrador: r.borrador, traido: r.traido, conversacion: r.conversacion, propuestas: r.propuestas },
          });
          notify(t("ch.created"));
        }
        if (alCrear) await alCrear(r.traido || r.borrador, r);
        return r.traido || r.borrador;
      }
      record({
        nivel: "aviso", origen: "agente", titulo: t("ch.log.no_draft"),
        datos: { conversacion: r.conversacion, propuestas: r.propuestas },
      });
      respuestas.hidden = false;
      respuestas.append(h("div", { class: "mensaje tuyo", text: mensaje }), mensajeAgente(r.respuesta, { acciones: r.acciones }));
      respuestas.scrollTop = respuestas.scrollHeight;
      idea.value = "";
      caja.vaciar();
      caja.ponerEtiqueta(t("ch.your_reply"));
      ejemplos.hidden = true;
      return false;
    } finally {
      espera.parar();
      if (alDespuesDeCrear) await alDespuesDeCrear();
    }
  }
  if (conBoton) caja.ponerAccion(button(t("cs.cta.crear"), crear, { class: "primario", icono: "flecha" }));
  const nodo = h("div", { class: "pila inicio-agente" },
    cabecera ? h("div", { class: "inicio-agente-cabecera" },
      h("span", { class: "inicio-agente-insignia", "aria-hidden": "true" }, icon("creador")),
      h("div", {}, h("h3", { text: t("ch.start_title") }),
        h("p", { class: "tenue", text: t("ch.start_text") }))) : null,
    respuestas, zonaEspera, avisoIA, caja.nodo, ejemplos);
  // uxyn contract 2: if the account has no AI at all, it is explained before typing (not after an error).
  void obtener("/api/agent/info").then((info) => {
    if (info?.ia && info.ia.disponible === false) clear(avisoIA, ayudaSinIA("", "uxyn_sin_ia", { breve: true }));
  }).catch(() => { /* no info: the turn errors explain it */ });
  return { nodo, crear };
}

export { prioridad, leerZip, leerAdjuntos, describirAdjuntos, agruparAdjuntos };
