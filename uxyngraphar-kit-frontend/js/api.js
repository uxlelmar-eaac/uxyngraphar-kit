// Panel API calls. On open, the URL carries a one-time code (#c=...) that is redeemed for an HttpOnly
// cookie: the page never sees or stores the token, and the history URL no longer opens the panel.

import { record, shouldSkipPath, summarize } from "./log.js";
import { t } from "./i18n/index.js";

const CODE = new URLSearchParams(location.hash.replace(/^#\/?/, "").split("?")[0]).get("c") || "";
export const WELCOME_IN_URL = /[#&](?:bienvenida|welcome)=1/.test(location.hash);
export const CAME_WITH_CODE = Boolean(CODE);

// Redeems the code from the URL (if any) for the session cookie. Without a code, the cookie the tab
// already holds is still valid.
export async function redeemCode() {
  if (!CODE) return true;
  try {
    const r = await fetch("/api/redeem", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: CODE, codigo: CODE }), credentials: "same-origin" });
    return r.ok;
  } catch {
    return false;
  }
}

// API errors (M-25): {"error": {code, message, action, pista}}. `action` suggests what the person can do
// and `pista` explains the next step when the message is technical.
// The `codigo`/`accion`/`mensaje` accessors keep the legacy Spanish fields readable from the views.
export class ApiError extends Error {
  constructor(message, code = "", action = "", hint = "") { super(message); this.code = code; this.action = action; this.hint = hint; }
  get codigo() { return this.code; }
  get accion() { return this.action; }
  get mensaje() { return this.message; }
  get pista() { return this.hint; }
}

let disconnectCallback = () => {};
export function onDisconnect(fn) { disconnectCallback = fn; }

// The tab lost its permission (403 "abrir_de_nuevo"): the panel restarted with another session,
// e.g. after an update.
let sessionLostCallback = () => {};
export function onSessionLost(fn) { sessionLostCallback = fn; }

export async function api(path, data, method) {
  const m = method || (data ? "POST" : "GET");
  let url = path;
  const options = { method: m, headers: { "Content-Type": "application/json" }, credentials: "same-origin" };
  if (m === "POST") options.body = JSON.stringify(data || {});
  else if (data) url += "?" + new URLSearchParams(data);
  const t0 = performance.now();
  const quiet = shouldSkipPath(path);
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    // Heartbeat and other quiet paths must not cover the UI with "the panel went down"
    // on a one-off network failure.
    if (!quiet) disconnectCallback();
    if (!quiet) {
      record({
        nivel: "error", origen: "api", titulo: `${m} ${path} ${t("log.api.offline")}`,
        ruta: path, ms: Math.round(performance.now() - t0), ok: false,
      });
    }
    throw new ApiError(t("common.error.no_connection"));
  }
  let body = {};
  try { body = await response.json(); } catch { /* empty response */ }
  const ms = Math.round(performance.now() - t0);
  if (response.ok) {
    if (!quiet) {
      record({
        nivel: "info", origen: "api", titulo: `${m} ${path}`,
        ruta: path, ms, ok: true,
        datos: m === "POST" ? { pedido: summarize(data), respuesta: summarize(body.ok) } : { respuesta: summarize(body.ok) },
      });
    }
    return body.ok;
  }
  const rawErr = typeof body.error === "object" && body.error ? body.error : { message: body.error || "" };
  const err = {
    message: rawErr.message || rawErr.mensaje || "",
    code: rawErr.code || rawErr.codigo || "",
    action: rawErr.action || rawErr.accion || "",
    hint: rawErr.pista || "",
  };
  if (!quiet) {
    record({
      nivel: "error", origen: "api", titulo: t("log.api.error_title", { method: m, path: path, status: response.status }),
      ruta: path, ms, ok: false,
      detalle: err.message || body.detalle || "",
      datos: { codigo: err.code, accion: err.action, detalle: body.detalle, registro: body.registro },
    });
  }
  if (response.status === 403 && (err.action === "abrir_de_nuevo" || err.action === "reopen")) {
    sessionLostCallback();
    throw new ApiError(t("common.error.no_permission"), err.code, err.action);
  }
  if (response.status === 500) {
    throw new ApiError(t("common.error.internal", { detail: body.detalle || t("common.error.no_detail"), log: body.registro || "panel.log" }), err.code, err.action);
  }
  if ((err.action === "registrar" || err.action === "register") && m === "POST" && data?.repo && !data._retry) {
    const { confirm } = await import("./ui.js");
    const yes = await confirm({ title: t("app.register_project.title"), text: t("app.register_project.text", { message: err.message }), yes: t("app.register_project.yes") });
    if (yes) {
      await api("/api/projects/add", { rutas: [data.repo] }, "POST");
      return api(path, { ...data, _retry: true }, method);
    }
  }
  const full = err.hint ? `${err.message}\npista: ${err.hint}` : err.message;
  throw new ApiError(full || t("common.error.generic"), err.code, err.action, err.hint);
}

export const get = (path, data) => api(path, data, "GET");
export const post = (path, data) => api(path, data || {}, "POST");

// Classifies a heartbeat response: "ok" (with the server state), "no_session" (403: another
// session) or "down".
export async function heartbeatOnce() {
  try {
    const r = await fetch("/api/heartbeat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: "{}", credentials: "same-origin" });
    if (r.ok) {
      let body = {};
      try { body = await r.json(); } catch { /* no body */ }
      return { kind: "ok", status: (body && typeof body.ok === "object" && body.ok) || {} };
    }
    return { kind: r.status === 403 ? "no_session" : "down" };
  } catch {
    return { kind: "down" };
  }
}

// Decides what to do with a heartbeat. Pure (no DOM) so it can be tested:
//  - "reload": the panel came back after a crash or a lost permission (the new cookie from another
//    tab is valid here too) or the process switched version -> the page reloads with the new code.
//  - "no_session" / "down": the matching notice is shown and the heartbeat keeps running to
//    reconnect on its own.
//  - "new_version": auto-update installed another version while this panel stayed open.
export function decideHeartbeat(result, memory) {
  if (result.kind === "no_session") { memory.lost = true; memory.failures = 0; return "no_session"; }
  if (result.kind === "down") {
    memory.failures = (memory.failures || 0) + 1;
    if (memory.failures >= 2) { memory.lost = true; return "down"; }
    return "wait";
  }
  memory.failures = 0;
  const e = result.status || {};
  if (memory.lost) return "reload";
  if (e.version && memory.version && e.version !== memory.version) return "reload";
  if (e.activa && e.version && e.activa !== e.version && memory.activeNotified !== e.activa) {
    memory.activeNotified = e.activa;
    return "new_version";
  }
  return "none";
}

// Heartbeat: the server knows a tab is open and the tab notices restarts, lost permissions and new versions.
export function startHeartbeat(seconds = 20, loadedVersion = "", callbacks = {}) {
  const memory = { version: loadedVersion, failures: 0, lost: false, activeNotified: "" };
  let inFlight = false;
  const beat = async () => {
    if (inFlight) return;
    inFlight = true;
    try {
      const decision = decideHeartbeat(await heartbeatOnce(), memory);
      if (decision === "no_session") sessionLostCallback();
      else if (decision === "down") disconnectCallback();
      else if (decision === "reload") location.reload();
      else if (decision === "new_version") callbacks.newVersion?.(memory.activeNotified, memory.version);
    } finally {
      inFlight = false;
    }
  };
  beat();
  setInterval(beat, seconds * 1000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) beat(); });
}

export async function waitForServer(attempts = 60) {
  for (let i = 0; i < attempts; i++) {
    await new Promise((r) => setTimeout(r, 1000));
    try {
      const r = await fetch("/api/session", { credentials: "same-origin" });
      if (r.ok) return true;
    } catch { /* still restarting */ }
  }
  return false;
}

let catalogCache = null;
export async function catalog(refresh = false) {
  if (!catalogCache || refresh) catalogCache = await get("/api/catalog");
  return catalogCache;
}

export const baseName = (path) => String(path || "").split(/[\\/]/).filter(Boolean).pop() || path;

// Spanish aliases (1.x compatibility): kept until the remaining views migrate (lots 2..15).
export {
  redeemCode as canjearCodigo, WELCOME_IN_URL as BIENVENIDA_EN_URL, CAME_WITH_CODE as VIENE_CON_CODIGO,
  ApiError as ErrorApi, onDisconnect as cuandoSeDesconecte, onSessionLost as cuandoPierdaSesion,
  get as obtener, post as enviar, heartbeatOnce as latidoUnaVez, decideHeartbeat as decidirLatido,
  startHeartbeat as latir, waitForServer as esperarServidor, catalog as catalogo, baseName as nombreDe,
};
