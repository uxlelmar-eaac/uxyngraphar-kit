import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

export {
  PREFERENCIAS,
  RAIZ,
  TODOS,
  PAPELERA,
  sinTildes,
  slugDe,
  porTitulo,
  leerPreferencias,
  guardarPreferencias,
  botonIcono,
  eliminarSistemas
} from "./mis-sistemas.pasos.js";

import { PREFERENCIAS, RAIZ, TODOS, PAPELERA, sinTildes, slugDe, porTitulo, leerPreferencias, guardarPreferencias, botonIcono, eliminarSistemas } from "./mis-sistemas.pasos.js";
import { instalar_arbol } from "./mis-sistemas.arbol.js";
import { instalar_acciones } from "./mis-sistemas.acciones.js";
import { instalar_tarjetas } from "./mis-sistemas.tarjetas.js";
import { instalar_pintar } from "./mis-sistemas.pintar.js";

export async function vista(...__args) {
  const s = {};
  s.params = __args[0];
  Object.assign(s, __args[1] || {});
  s.datos = await obtener("/api/mis-sistemas");
  s.proyectos = [];
  s.borradores = null;
  s.pref = { orden: "manual", plegadas: [], ...leerPreferencias() };
  instalar_arbol(s);
  instalar_acciones(s);
  instalar_tarjetas(s);
  instalar_pintar(s);
  s.actual = s.params.carpeta || s.pref.carpeta || TODOS;
  s.filtros = { texto: "", familia: "", archivo: "" };
  s.elegidos = new Set();
  s.arrastre = null;
  obtener("/api/proyectos").then((l) => { s.proyectos = l || []; s.pintar(); }).catch(() => {});
  s.arbol = h("nav", { class: "arbol-carpetas", "aria-label": "Carpetas de Mis sistemas" });
  s.buscar = h("input", { type: "search", placeholder: "Buscar por título o id…", "aria-label": "Buscar sistema" });
  s.buscar.addEventListener("input", () => { s.filtros.texto = s.buscar.value.trim().toLowerCase(); s.pintar(); });
  s.familia = h("select", { "aria-label": "Filtrar por familia" }, h("option", { value: "", texto: "Todas las familias" }),
      Object.entries(FAMILIAS).map(([v, t]) => h("option", { value: v, texto: t })));
  s.familia.addEventListener("change", () => { s.filtros.familia = s.familia.value; s.pintar(); });
  s.orden = h("select", { "aria-label": "Ordenar" },
      [["manual", "Orden: el mío (arrastrando)"], ["titulo", "Orden: por título"], ["estado", "Orden: primero lo pendiente"], ["familia", "Orden: por familia"]]
        .map(([v, t]) => h("option", { value: v, selected: v === s.pref.orden, texto: t })));
  s.orden.addEventListener("change", () => { s.pref.orden = s.orden.value; guardarPreferencias(s.pref); s.pintar(); });
  s.archivo = h("select", { "aria-label": "Filtrar por archivados" },
      [["", "Todos (también archivados)"], ["taller", "Solo los del Taller"], ["archivados", "Solo archivados"], ["local", "Solo en este equipo"], ["web", "Solo en la web"], ["papelera", "En la papelera"]].map(([v, t]) => h("option", { value: v, texto: t })));
  s.archivo.addEventListener("change", () => { s.filtros.archivo = s.archivo.value; s.pintar(); });
  s.herramientas = h("div", { class: "herramientas-proyectos" }, s.buscar, s.familia, s.archivo, s.orden,
      boton("Nueva carpeta", () => s.nuevaCarpeta(s.carpeta(s.actual) ? s.actual : null), { clase: "pequeno", icono: "carpeta" }));
  s.barraSeleccion = h("div", { class: "barra-seleccion", hidden: true });
  s.contenido = h("div", { class: "mis-sistemas-contenido" });
  s.zona = h("div", { class: "mis-sistemas" }, s.arbol, s.contenido);
  s.pintar();
  return h("div", {}, cabecera("Mis sistemas", "Todo lo que desarrollas: en tu equipo, solo en la web, archivado o instalado. Es la misma lista que el Taller. Las carpetas solo ordenan esta vista: no mueven nada en el disco ni tocan el servidor.",
      boton("Crear sistema", () => s.ir("creador"), { clase: "primario", icono: "mas" })), s.zona);
}
