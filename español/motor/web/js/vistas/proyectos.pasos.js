import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, elegirVarios, pedirDatos, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

export const COLORES = [["oro", "Oro"], ["naranja", "Naranja"], ["verde", "Verde"], ["rojo", "Rojo"], ["arena", "Arena"], ["gris", "Gris"]];

export const SIN_CARPETA = "_sin";

export const PREFERENCIAS = "uxyn-proyectos";

export const ORG_VACIA = { carpetas: [], etiquetas: [], proyectos: {}, orden: [] };

export function estadoProyecto(p) {
  if (!p.existe) return insignia("carpeta no encontrada", "mal");
  if (p.alterados) return insignia(`${p.alterados} alterado(s)`, "mal");
  if (p.actualizables) return insignia(`${p.actualizables} actualización(es)`, "aviso");
  if (!p.sistemas.length) return insignia("sin sistemas");
  return insignia("al día", "bien");
}

export const detalleSistemas = (p) => [p.sistemas.length ? `${p.sistemas.length} sistema(s)` : "Sin sistemas instalados",
  p.modo ? ` · ${MODOS[p.modo]?.titulo || p.modo}` : ""];

export function tarjetaProyecto(p, ir, alQuitar) {
  const abrir = () => ir("proyecto", { ruta: p.ruta });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("div", {}, h("h3", { texto: p.nombre }), h("div", { class: "tenue", texto: p.grupo })), estadoProyecto(p)),
    h("div", { class: "tenue" }, detalleSistemas(p)),
    h("div", { class: "acciones" }, p.existe ? boton("Abrir", abrir, { clase: "primario pequeno" }) : null,
      alQuitar ? boton("Quitar de la lista", alQuitar, { clase: "fantasma pequeno" }) : null));
}

export const atencion = (p) => !p.existe || p.alterados > 0 || p.actualizables > 0;

export const gravedad = (p) => (!p.existe || p.alterados ? 0 : p.actualizables ? 1 : !p.sistemas.length ? 2 : 3);

export const porNombre = (a, b) => a.nombre.localeCompare(b.nombre, "es", { sensitivity: "base" });

export const aSlug = (texto) => String(texto || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase()
  .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);

export function leerPreferencias() {
  try { return JSON.parse(localStorage.getItem(PREFERENCIAS)) || {}; } catch { return {}; }
}

export function guardarPreferencias(p) {
  try { localStorage.setItem(PREFERENCIAS, JSON.stringify(p)); } catch { /* sin almacenamiento: no se recuerda */ }
}

export function selectorColor(actual) {
  const radios = COLORES.map(([valor, texto]) => h("input", { type: "radio", name: "color", value: valor, checked: valor === actual, "aria-label": texto }));
  return {
    nodo: h("div", { class: "colores", role: "radiogroup", "aria-label": "Color" },
      COLORES.map(([valor, texto], i) => h("label", { class: `muestra color-${valor}`, title: texto }, radios[i]))),
    valor: () => radios.find((r) => r.checked)?.value || actual,
  };
}

export const botonIcono = (nombre, etiqueta, accion) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": etiqueta, title: etiqueta, "aria-haspopup": "menu" }, icono(nombre));
  b.addEventListener("click", () => accion(b));
  return b;
};
