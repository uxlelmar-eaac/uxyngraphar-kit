import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";
import { arbolDeRutas } from "./editor-archivos.pasos.js";


export async function visorBorradorWeb(slug, { alTraer = null } = {}) {
  const cuerpo = h("div", { class: "ide visor-web" }, h("div", { class: "cargando" }, h("div", { class: "giro" }), "Leyendo el borrador de la web…"));
  let datos;
  try {
    datos = await obtener("/api/creador/borrador", { slug });
  } catch (e) {
    vaciar(cuerpo, h("p", { class: "tenue", texto: `No se pudieron leer sus archivos: ${e.message || e}` }));
    return cuerpo;
  }
  const rutas = datos.rutas || Object.keys(datos.archivos || {}).sort();
  const plegadas = new Set();
  let activa = rutas.find((r) => r === "sistema.uxyn.md") || rutas[0] || null;
  const arbol = h("ul", { class: "ide-arbol-lista", role: "tree", "aria-label": `Archivos de ${slug} en la web` });
  const visor = h("div", { class: "visor-web-contenido" });
  const pintar = () => {
    const items = [];
    const recorrer = (nodo, prefijo, nivel) => {
      for (const nombre of [...nodo.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefijo ? `${prefijo}/${nombre}` : nombre;
        items.push(h("li", { role: "treeitem", class: "ide-nodo es-carpeta", "aria-expanded": String(!plegadas.has(rel)) },
          h("div", { class: "ide-nodo-fila", style: `--nivel:${nivel}` },
            h("button", { type: "button", class: "ide-nodo-nombre", onclick: () => { if (plegadas.has(rel)) plegadas.delete(rel); else plegadas.add(rel); pintar(); } },
              h("span", { class: "ide-flecha", texto: plegadas.has(rel) ? "▸" : "▾" }), icono("carpeta"), h("span", { class: "ide-nodo-texto", texto: nombre })))));
        if (!plegadas.has(rel)) recorrer(nodo.carpetas.get(nombre), rel, nivel + 1);
      }
      for (const rel of [...nodo.archivos].sort((a, b) => a.localeCompare(b))) {
        items.push(h("li", { role: "treeitem", class: `ide-nodo es-archivo${rel === activa ? " activo" : ""}` },
          h("div", { class: "ide-nodo-fila", style: `--nivel:${nivel}` },
            h("button", { type: "button", class: "ide-nodo-nombre", title: rel, onclick: () => { activa = rel; pintar(); } },
              h("span", { class: "ide-flecha" }), icono("lista"), h("span", { class: "ide-nodo-texto", texto: rel.split("/").pop() })))));
      }
    };
    recorrer(arbolDeRutas(rutas), "", 0);
    vaciar(arbol, items.length ? items : h("li", { class: "tenue", texto: "El borrador no tiene archivos." }));
    vaciar(visor, activa
      ? [h("div", { class: "fila separada ide-diff-cabeza" }, h("b", { texto: activa }), h("span", { class: "insignia", texto: "solo lectura" })),
        h("pre", { class: "visor-web-texto", tabindex: "0", texto: datos.archivos[activa] ?? "" })]
      : h("p", { class: "tenue", texto: "Elige un archivo." }));
  };
  pintar();
  vaciar(cuerpo,
    h("div", { class: "visor-web-cabeza fila separada" },
      h("div", {}, h("b", { texto: `Archivos en la web (${rutas.length})` }),
        h("div", { class: "tenue", texto: `Revisión ${datos.revision}. Todas las carpetas y tipos de archivo; para editarlos, tráelo a este equipo.` })),
      alTraer ? boton("Traer para editar", alTraer, { clase: "primario pequeno", icono: "descargar" }) : null),
    h("div", { class: "visor-web-cuerpo" }, h("div", { class: "ide-arbol" }, arbol), visor));
  return cuerpo;
}
