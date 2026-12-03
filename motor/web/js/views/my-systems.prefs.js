// Preferencias e identificadores de la vista Mis sistemas.

import { h, icono } from "../ui.js";
import { getLocale } from "../i18n/index.js";

export const PREFERENCIAS = "uxyn-mis-sistemas";
export const RAIZ = "_raiz";
export const TODOS = "_todos";
export const PAPELERA = "_papelera";

const sinTildes = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
export const slugDe = (titulo) => sinTildes(titulo).toLowerCase().replace(/[^a-z]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-+$/, "");
export const porTitulo = (a, b) => a.titulo.localeCompare(b.titulo, getLocale(), { sensitivity: "base" });
export { sinTildes };

export function leerPreferencias() {
  try { return JSON.parse(localStorage.getItem(PREFERENCIAS)) || {}; } catch { return {}; }
}
export function guardarPreferencias(p) {
  try { localStorage.setItem(PREFERENCIAS, JSON.stringify(p)); } catch { /* sin almacenamiento: no se recuerda */ }
}

export const botonIcono = (nombre, etiqueta, accion) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": etiqueta, title: etiqueta, "aria-haspopup": "menu" }, icono(nombre));
  b.addEventListener("click", (e) => { e.stopPropagation(); accion(b); });
  return b;
};