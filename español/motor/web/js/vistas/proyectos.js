import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, elegirVarios, pedirDatos, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

export {
  COLORES,
  SIN_CARPETA,
  PREFERENCIAS,
  ORG_VACIA,
  estadoProyecto,
  detalleSistemas,
  tarjetaProyecto,
  atencion,
  gravedad,
  porNombre,
  aSlug,
  leerPreferencias,
  guardarPreferencias,
  selectorColor,
  botonIcono
} from "./proyectos.pasos.js";

import { COLORES, SIN_CARPETA, PREFERENCIAS, ORG_VACIA, estadoProyecto, detalleSistemas, tarjetaProyecto, atencion, gravedad, porNombre, aSlug, leerPreferencias, guardarPreferencias, selectorColor, botonIcono } from "./proyectos.pasos.js";
import { instalar_organizacion } from "./proyectos.organizacion.js";
import { instalar_tarjetas } from "./proyectos.tarjetas.js";
import { instalar_pintar } from "./proyectos.pintar.js";

export async function vista(...__args) {
  const s = {};
  s.params = __args[0];
  Object.assign(s, __args[1] || {});
  s._params = s.params;
  const [lista, orgGuardada, gruposGuardados] = await Promise.all([obtener("/api/proyectos"),
      obtener("/api/organizacion").catch(() => ORG_VACIA), obtener("/api/grupos").catch(() => ({}))]);
  s.lista = lista;
  s.org = orgGuardada;
  s.grupos = gruposGuardados;
  s.arrastre = null;
  s.pref = { orden: "manual", vista: "tarjetas", plegadas: [], ...leerPreferencias() };
  s.filtros = { texto: "", etiquetas: new Set(), estado: "todos" };
  instalar_organizacion(s);
  instalar_tarjetas(s);
  instalar_pintar(s);
  if (!lista.length) {
      return h("div", {}, cabecera("Proyectos", "Los proyectos que gestionas desde el panel."),
        vacio("Aún no hay proyectos", "Añade la carpeta de un proyecto, o una carpeta que contenga varios, y aparecerán aquí.",
          boton("Añadir proyectos", s.agregar, { clase: "primario", icono: "mas" })));
    }
  s.buscar = h("input", { type: "search", placeholder: "Buscar por nombre, carpeta del disco, etiqueta o grupo…", "aria-label": "Buscar proyecto" });
  s.buscar.addEventListener("input", () => { s.filtros.texto = s.buscar.value.trim().toLowerCase(); s.pintar(); });
  s.estado = h("select", { "aria-label": "Filtrar por estado" },
      [["todos", "Todos los estados"], ["atencion", "Necesitan atención"], ["al-dia", "Al día"], ["sin-sistemas", "Sin sistemas"]]
        .map(([v, t]) => h("option", { value: v, texto: t })));
  s.estado.addEventListener("change", () => { s.filtros.estado = s.estado.value; s.pintar(); });
  s.orden = h("select", { "aria-label": "Ordenar" },
      [["manual", "Orden: el mío (arrastrando)"], ["nombre", "Orden: por nombre"], ["estado", "Orden: primero lo que pide atención"]]
        .map(([v, t]) => h("option", { value: v, selected: v === s.pref.orden, texto: t })));
  s.orden.addEventListener("change", () => { s.pref.orden = s.orden.value; guardarPreferencias(s.pref); s.pintar(); });
  s.vistas = [["tarjetas", "rejilla", "Ver como tarjetas"], ["lista", "lista", "Ver como lista"]].map(([v, ic, t]) => {
      const b = h("button", { type: "button", class: "boton pequeno solo-icono", "aria-label": t, title: t, "aria-pressed": String(s.pref.vista === v) }, icono(ic));
      b.addEventListener("click", () => {
        s.pref.vista = v;
        guardarPreferencias(s.pref);
        for (const x of s.vistas) x.setAttribute("aria-pressed", String(x === b));
        s.pintar();
      });
      return b;
    });
  s.herramientas = h("div", { class: "herramientas-proyectos" }, s.buscar, s.estado, s.orden, h("div", { class: "conmutador-vista", role: "group", "aria-label": "Vista" }, s.vistas));
  s.barraEtiquetas = h("div", { class: "barra-etiquetas" });
  s.resumen = h("div", { class: "resumen-proyectos" });
  s.zona = h("div", { class: "organizador" });
  s.pintar();
  s.zonaGrupos = h("div", { class: "seccion pila" });
  if (lista.length > 1) s.pintarGrupos();
  return h("div", { class: "mis-proyectos" },
      cabecera("Proyectos", "Ordénalos en carpetas y con etiquetas, arrastrando. Ábrelos para instalar sistemas o cambiar su flujo.",
        boton("Flujos guardados", () => s.ir("flujos"), { clase: "fantasma", icono: "flujos" }),
        boton("Nueva carpeta", s.nuevaCarpeta, { icono: "carpeta" }),
        boton("Añadir proyectos", s.agregar, { clase: "primario", icono: "mas" })),
      h("div", { class: "pila" }, s.herramientas, s.barraEtiquetas, s.resumen),
      s.zona,
      lista.length > 1 ? s.zonaGrupos : null);
}
