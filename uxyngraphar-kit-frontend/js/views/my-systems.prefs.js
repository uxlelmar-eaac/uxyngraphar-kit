// Preferences and identifiers of the My systems view.

import { h, icon } from "../ui.js";
import { getLocale } from "../i18n/index.js";

export const PREFS_KEY = "uxyn-mis-sistemas";
export const ROOT_ID = "_raiz";
export const ALL_ID = "_todos";
export const TRASH_ID = "_papelera";

const stripAccents = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
export const slugOf = (title) => stripAccents(title).toLowerCase().replace(/[^a-z]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-+$/, "");
export const byTitle = (a, b) => a.titulo.localeCompare(b.titulo, getLocale(), { sensitivity: "base" });
export { stripAccents };

export function readPrefs() {
  try { return JSON.parse(localStorage.getItem(PREFS_KEY)) || {}; } catch { return {}; }
}
export function savePrefs(p) {
  try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch { /* no storage: not remembered */ }
}

export const iconButton = (name, label, action) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": label, title: label, "aria-haspopup": "menu" }, icon(name));
  b.addEventListener("click", (e) => { e.stopPropagation(); action(b); });
  return b;
};

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export {
  PREFS_KEY as PREFERENCIAS, ROOT_ID as RAIZ, ALL_ID as TODOS, TRASH_ID as PAPELERA,
  stripAccents as sinTildes, slugOf as slugDe, byTitle as porTitulo, readPrefs as leerPreferencias,
  savePrefs as guardarPreferencias, iconButton as botonIcono,
};
