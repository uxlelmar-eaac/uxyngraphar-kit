// Pure logic of the file-review annotations (no DOM), same as the web
// (uxyngraphar-frontend, creator/annotations.ts): locating a quote in the text, splitting the text into
// segments with their marks and building the request for uxyn.

import { t } from "../i18n/index.js";

/** Where the annotation is today in `text`: its positions if still valid, or the searched quote; null if gone. */
export function ubicar(texto, a) {
  const cita = String(a?.cita || "");
  if (!cita) return null;
  if (Number.isInteger(a.inicio) && texto.slice(a.inicio, a.fin) === cita) return [a.inicio, a.fin];
  const i = texto.indexOf(cita);
  return i < 0 ? null : [i, i + cita.length];
}

/**
 * Segments of the text with the annotations located: [{texto, anotacion|null}] (schema read by tests and
 * the review view). If two overlap, the first wins and the other is not painted (it stays in the side list).
 */
export function tramos(texto, anotaciones) {
  const located = (anotaciones || [])
    .map((a) => ({ a, r: ubicar(texto, a) }))
    .filter((x) => x.r)
    .sort((x, y) => x.r[0] - y.r[0]);
  const out = [];
  let pos = 0;
  for (const { a, r: [ini, fin] } of located) {
    if (ini < pos) continue;
    if (ini > pos) out.push({ texto: texto.slice(pos, ini), anotacion: null });
    out.push({ texto: texto.slice(ini, fin), anotacion: a });
    pos = fin;
  }
  if (pos < texto.length || !out.length) out.push({ texto: texto.slice(pos), anotacion: null });
  return out;
}

// The uxyn/agent prompts are a cross-language contract with `anotaciones.py` (test compares them
// verbatim), so they stay as the original Spanish literals instead of going through t().
const quoteLine = (a) => {
  let cita = String(a.cita || "").split(/\s+/).filter(Boolean).join(" ");
  if (cita.length > 300) cita = `${cita.slice(0, 297)}…`;
  return a.tipo === "nota"
    ? `- ${a.archivo}: «${cita}» → nota: ${a.nota}`
    : `- ${a.archivo}: «${cita}» (resaltado: revisa y mejora este fragmento)`;
};

/** The message uxyn receives with the open notes and highlights ("" if none). Same as anotaciones.py. */
export function pedidoParaUxyn(anotaciones) {
  const open = (anotaciones || []).filter((a) => (a.estado || "abierta") === "abierta");
  if (!open.length) return "";
  const lines = open.map((a) => quoteLine(a));
  return "Revisa mis notas y resaltados de este sistema y úsalos como guía para mejorarlo. Para cada uno, cambia "
    + "lo que pide la nota o mejora el fragmento resaltado, y añade lo que haga falta en otros archivos para que "
    + "el sistema sea coherente. Déjalo todo en «Por revisar».\n\n" + lines.join("\n");
}

/** Prompt ready to paste into a local agent (Claude Code, Cursor, Codex, Gemini CLI...). */
export function pedidoParaAgente(sistemaId, anotaciones) {
  const open = (anotaciones || []).filter((a) => (a.estado || "abierta") === "abierta");
  if (!open.length) return "";
  const lines = open.map((a) => quoteLine(a));
  return `Sistema «${sistemaId}». Aplica estas notas y resaltados de revisión, manteniendo coherencia en todo el sistema:\n\n`
    + lines.join("\n");
}
