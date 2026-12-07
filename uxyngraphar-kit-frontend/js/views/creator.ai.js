// AI model picker and shared diff helpers for the Creator.

import { obtener } from "../api.js";
import { h } from "../ui.js";
import { t } from "../i18n/index.js";
import { PREFIJO_CREAR as PREFIJO } from "./creator-home.js"; // creator-home.js: migrated in a later batch

// Beyond this many lines the LCS table is too big: fall back to a whole-file replace diff.
const MAX_LCS_LINES = 800;

export async function selectorIA() {
  const sel = h("select", { "aria-label": t("cai.pick_aria") },
    h("option", { value: "agente|", text: t("cai.opt_agent") }),
    h("option", { value: "servidor|", text: t("cai.opt_server") }));
  try {
    for (const m of await obtener("/api/creator/models")) {
      sel.append(h("option", m.suscripcion
        ? { value: `${m.proveedor}|`, "data-suscripcion": "1", text: t("cai.opt_sub", { name: m.nombre, risk: m.riesgo === "bajo" ? "" : t("cai.risk_note") }) }
        : { value: `${m.proveedor}|${m.modelo}`, text: t("cai.opt_local", { modelo: m.modelo, server: m.proveedor === "ollama" ? "Ollama" : "LM Studio" }) }));
    }
  } catch { /* no local models: account only */ }
  try {
    const cuenta = await obtener("/api/account");
    if (cuenta?.tipo !== "sesion" && sel.options.length > 2 && !sel.options[2].dataset.suscripcion) sel.selectedIndex = 2;
  } catch { /* no account data */ }
  const elegido = () => { const [proveedor, modelo] = sel.value.split("|"); return { proveedor, modelo }; };
  return { sel, elegido };
}

export function filtrarPropuestasPendientes(todas) {
  return (todas || []).filter((x) => {
    const estado = String(x.estado || "").toUpperCase();
    if (estado && estado !== "PENDING" && estado !== "PENDIENTE") return false;
    return (x.archivos || []).some((a) => String(a.estado || "").toLowerCase() === "pendiente");
  });
}

export function textoMostrado(texto) {
  const limpio = String(texto || "").trim();
  return limpio.startsWith(PREFIJO) ? limpio.slice(PREFIJO.length).trim() || limpio : limpio;
}

export function diferenciasLineas(antes, despues) {
  const a = String(antes || "").split("\n");
  const b = String(despues || "").split("\n");
  if (a.length > MAX_LCS_LINES || b.length > MAX_LCS_LINES) {
    return [...a.map((texto) => ({ tipo: "quitada", texto })), ...b.map((texto) => ({ tipo: "nueva", texto }))];
  }
  const table = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      table[i][j] = a[i] === b[j] ? table[i + 1][j + 1] + 1 : Math.max(table[i + 1][j], table[i][j + 1]);
    }
  }
  const out = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { out.push({ tipo: "igual", texto: a[i] }); i++; j++; }
    else if (table[i + 1][j] >= table[i][j + 1]) out.push({ tipo: "quitada", texto: a[i++] });
    else out.push({ tipo: "nueva", texto: b[j++] });
  }
  while (i < a.length) out.push({ tipo: "quitada", texto: a[i++] });
  while (j < b.length) out.push({ tipo: "nueva", texto: b[j++] });
  return out;
}

export function vistaDiferencias(antes, despues) {
  const lineas = diferenciasLineas(antes, despues);
  return h("pre", { class: "diferencias", "aria-label": t("ec.diff_aria") },
    lineas.map((l) => h("div", { class: `dif-${l.tipo}`, text: `${l.tipo === "nueva" ? "+ " : l.tipo === "quitada" ? "\u2212 " : "  "}${l.texto}` })));
}
