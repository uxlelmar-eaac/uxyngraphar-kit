// Panel log bus: a single history for the Creator drawer and the "Logs" section.
// No tokens or secrets; summarized and truncated bodies.

import { t } from "./i18n/index.js";

const STORAGE_KEY = "uxyn-panel-logs";
const MAX_ENTRIES = 500;
const SECRET_KEYS = /^(token|codigo|password|clave|secret|authorization|cookie|sesion|session|api[_-]?key)$/i;
const SKIP_PATHS = new Set(["/api/heartbeat", "/api/agent/progress", "/api/logs"]);

let entries = [];
const listeners = new Set();
let seq = 0;

try {
  const raw = sessionStorage.getItem(STORAGE_KEY);
  if (raw) {
    const list = JSON.parse(raw);
    if (Array.isArray(list)) {
      entries = list.slice(0, MAX_ENTRIES);
      seq = entries.reduce((n, e) => Math.max(n, Number(e.id) || 0), 0);
    }
  }
} catch { /* no storage */ }

function persist() {
  try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify(entries.slice(0, 200))); } catch { /* */ }
}

function notifyListeners() {
  for (const fn of listeners) {
    try { fn(entries); } catch { /* broken listener */ }
  }
}

/** Summarizes a value for the log (no secrets, no huge texts). */
export function summarize(value, depth = 0) {
  if (value == null) return value;
  if (typeof value === "string") return value.length > 240 ? `${value.slice(0, 240)}...[${value.length}]` : value;
  if (typeof value !== "object") return value;
  if (depth > 3) return "[...]";
  if (Array.isArray(value)) {
    if (value.length && value[0] && typeof value[0] === "object" && ("nombre" in value[0] || "name" in value[0])) {
      return value.slice(0, 20).map((a) => ({
        nombre: a.nombre || a.name,
        chars: typeof a.contenido === "string" ? a.contenido.length : (typeof a.content === "string" ? a.content.length : undefined),
      }));
    }
    return value.slice(0, 30).map((x) => summarize(x, depth + 1));
  }
  const out = {};
  for (const [k, v] of Object.entries(value)) {
    if (SECRET_KEYS.test(k)) { out[k] = t("log.hidden"); continue; }
    if (k === "contenido" || k === "content" || k === "despues" || k === "antes") {
      out[k] = typeof v === "string" ? t("log.text_chars", { count: v.length }) : summarize(v, depth + 1);
      continue;
    }
    out[k] = summarize(v, depth + 1);
  }
  return out;
}

/**
 * Adds one entry. The entry schema (`nivel`, `origen`, `titulo`, `detalle`, `ruta`, `ms`, `ok`,
 * `datos`) is shared with the server events (GET /api/registros) and the Logs view, so the keys stay.
 * @param {{ nivel?: string, origen?: string, titulo: string, detalle?: string, ruta?: string, ms?: number, ok?: boolean, datos?: unknown }} entry
 */
export function record(entry) {
  const item = {
    id: ++seq,
    t: new Date().toISOString(),
    nivel: entry.nivel || "info",
    origen: entry.origen || "sistema",
    titulo: String(entry.titulo || ""),
    detalle: entry.detalle != null ? String(entry.detalle) : undefined,
    ruta: entry.ruta,
    ms: entry.ms,
    ok: entry.ok,
    datos: entry.datos !== undefined ? summarize(entry.datos) : undefined,
  };
  entries = [item, ...entries].slice(0, MAX_ENTRIES);
  persist();
  notifyListeners();
  return item;
}

export function list({ nivel, origen } = {}) {
  return entries.filter((e) => (!nivel || e.nivel === nivel) && (!origen || e.origen === origen));
}

export function clear() {
  entries = [];
  persist();
  notifyListeners();
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function exportText(filter = {}) {
  return list(filter).map((e) => {
    const parts = [`[${e.t}] ${e.nivel.toUpperCase()} ${e.origen} ${e.titulo}`];
    if (e.ruta) parts.push(`  ruta: ${e.ruta}`);
    if (e.ms != null) parts.push(`  ms: ${e.ms}`);
    if (e.ok === false) parts.push("  ok: false");
    if (e.detalle) parts.push(`  ${e.detalle}`);
    if (e.datos !== undefined) {
      try { parts.push(`  datos: ${JSON.stringify(e.datos)}`); } catch { parts.push(`  datos: ${t("log.not_serializable")}`); }
    }
    return parts.join("\n");
  }).join("\n\n");
}

export function errorCount() {
  return entries.filter((e) => e.nivel === "error").length;
}

export function shouldSkipPath(path) {
  const base = String(path || "").split("?")[0];
  return SKIP_PATHS.has(base);
}

/** Merges server events (GET /api/registros) without duplicating by server id. */
export function mergeServer(list) {
  if (!Array.isArray(list) || !list.length) return;
  const seen = new Set(entries.filter((e) => e.sid).map((e) => e.sid));
  const fresh = [];
  for (const e of list) {
    const sid = e.id != null ? `s${e.id}` : null;
    if (sid && seen.has(sid)) continue;
    fresh.push({
      id: ++seq,
      sid,
      t: e.t || new Date().toISOString(),
      nivel: e.nivel || (e.ok === false ? "error" : "info"),
      origen: e.origen || "panel",
      titulo: e.titulo || `${e.metodo || ""} ${e.ruta || ""}`.trim() || t("log.panel.event"),
      detalle: e.detalle,
      ruta: e.ruta,
      ms: e.ms,
      ok: e.ok,
      datos: e.datos !== undefined ? summarize(e.datos) : undefined,
    });
  }
  if (!fresh.length) return;
  entries = [...fresh, ...entries].slice(0, MAX_ENTRIES);
  persist();
  notifyListeners();
}

// Spanish aliases (1.x compatibility): kept until the remaining views migrate (lots 2..15).
export {
  record as anotar, summarize as resumir, list as listar, clear as vaciar, subscribe as suscribir,
  exportText as exportarTexto, errorCount as contadorErrores, shouldSkipPath as debeOmitirRuta,
  mergeServer as incorporarServidor,
};
