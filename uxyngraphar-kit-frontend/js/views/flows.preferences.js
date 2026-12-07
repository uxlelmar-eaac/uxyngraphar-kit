// Preferences and shared utilities of the Flows view.

import { t } from "../i18n/index.js";

// Family ids are data (catalog values); only the labels translate.
export const FAMILIAS = {
  proceso: "flows.family.proceso", codigo: "flows.family.codigo", arquitectura: "flows.family.arquitectura", documentacion: "flows.family.documentacion",
  seguridad: "flows.family.seguridad", producto: "flows.family.producto", plataforma: "flows.family.plataforma",
};

export const estado = {
  texto: "",
  modo: "",
  orden: readPref("orden", "nombre"),
  seleccionado: "",
  listaColapsada: readPref("lista-colapsada", "0") === "1",
};

export function readPref(key, fallback) {
  try { return localStorage.getItem(`uxyn-flujos-${key}`) || fallback; } catch { return fallback; }
}
export function savePref(key, value) {
  try { localStorage.setItem(`uxyn-flujos-${key}`, value); } catch { /* */ }
}

export const systemsText = (n) => t("tool.library.count", { count: n });
export const projectsText = (n) => t("flows.projects_count", { count: n });

export const formatDate = (text) => {
  const [d] = String(text || "").split(" ");
  const [y, m, day] = d.split("-");
  return y && m && day ? `${Number(day)}/${Number(m)}/${y}` : text;
};

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export {
  readPref as leerPreferencia,
  savePref as guardarPreferencia,
  systemsText as sistemasTexto,
  projectsText as proyectosTexto,
  formatDate as fecha,
};
