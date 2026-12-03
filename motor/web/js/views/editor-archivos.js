import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";

export {
  PREFERIDOS,
  RE_ARCHIVO_LINEA,
  arbolDeRutas,
  tamanoLegible,
  vistaBinaria,
  erroresPorArchivo
} from "./editor-archivos.pasos.js";

export { visorBorradorWeb } from "./editor-archivos.visor.js";

import { PREFERIDOS, RE_ARCHIVO_LINEA, arbolDeRutas, tamanoLegible, vistaBinaria, erroresPorArchivo } from "./editor-archivos.pasos.js";
import { instalar_arbol } from "./editor-archivos.arbol.js";
import { instalar_edicion } from "./editor-archivos.edicion.js";
import { instalar_util } from "./editor-archivos.util.js";

export async function explorador(...__args) {
  const s = {};
  s.id = __args[0];
  Object.assign(s, { alGuardado: async () => {}, alCambiarArchivos: async () => {} }, __args[1] || {});
  s.rutas = [];
  s.virtuales = new Set();
  s.claveArbol = `uxyn-editor-plegadas-${s.id}`;
  s.plegadas = new Set();
  try { s.plegadas = new Set(JSON.parse(localStorage.getItem(s.claveArbol) || "[]")); } catch { /* */ }
  s.pestanas = [];
  s.activa = null;
  s.errores = { mapa: new Map(), generales: [] };
  s.modoPrevia = "editor";
  try { s.modoPrevia = localStorage.getItem("uxyn-editor-previa") || "editor"; } catch { /* */ }
  s.estado = h("div", { class: "ide-estado", "aria-live": "polite" });
  instalar_arbol(s);
  instalar_edicion(s);
  instalar_util(s);
  s.editor = crearEditor({
      alCambiar: (v) => {
        if (s.activa?.tipo !== "archivo") return;
        s.activa.texto = v;
        s.marcarSucias();
        s.programarPrevia();
      },
      alGuardar: () => s.guardar().catch((e) => avisar(e.message || String(e), "mal")),
      alCursor: () => s.pintarEstado(),
    });
  s.zonaDiff = h("div", { class: "ide-diff", hidden: true });
  s.vacio = h("div", { class: "ide-vacio tenue", texto: "Elige un archivo en el árbol (o crea uno) para verlo aquí." });
  s.previa = h("div", { class: "ide-previa", "aria-label": "Vista previa", hidden: true });
  s.arbol = h("ul", { class: "ide-arbol-lista", role: "tree", "aria-label": "Archivos del sistema" });
  s.barraPestanas = h("div", { class: "ide-pestanas", role: "tablist", "aria-label": "Archivos abiertos" });
  s.problemas = h("details", { class: "ide-problemas" });
  s.selPrevia = h("select", { "aria-label": "Vista previa de Markdown", class: "ide-sel-previa" },
      [["editor", "Solo editor"], ["dividido", "Editor y vista previa"], ["previa", "Solo vista previa"]].map(([v, t]) => h("option", { value: v, texto: t, selected: v === s.modoPrevia })));
  s.zonaBinaria = h("div", { class: "ide-binario", hidden: true });
  s.trabajo = h("div", { class: "ide-trabajo" }, s.editor.nodo, s.zonaDiff, s.zonaBinaria, s.vacio);
  s.divPrevia = divisor(s.trabajo, "--ancho-previa", "uxyn-editor-ancho-previa", { minimo: 200, maximo: 900, inicial: 420, invertir: true });
  s.divPrevia.classList.add("ide-div-previa");
  s.trabajo.append(s.divPrevia, s.previa);
  s.temporizadorPrevia = 0;
  s.selPrevia.addEventListener("change", () => {
      s.modoPrevia = s.selPrevia.value;
      try { localStorage.setItem("uxyn-editor-previa", s.modoPrevia); } catch { /* */ }
      s.mostrarActiva();
    });
  s.botonGuardarTodo = boton("Guardar todo", () => s.guardarTodo(), { clase: "pequeno", icono: "check" });
  s.botonGuardarTodo.hidden = true;
  s.ide = h("div", { class: "ide" });
  s.ampliar = h("button", { type: "button", class: "boton pequeno fantasma ide-ampliar", "aria-pressed": "false", title: "Usar toda la ventana para editar", texto: "Ampliar" });
  s.ampliar.addEventListener("click", () => {
      const si = !s.ide.classList.contains("ampliado");
      s.ide.classList.toggle("ampliado", si);
      s.ampliar.textContent = si ? "Reducir" : "Ampliar";
      s.ampliar.setAttribute("aria-pressed", String(si));
      if (s.activa?.tipo === "archivo") s.editor.enfocar();
    });
  s.verArbol = boton("Archivos", () => s.ide.classList.toggle("con-arbol"), { clase: "pequeno ide-ver-arbol", icono: "lista" });
  s.lateral = h("aside", { class: "ide-arbol", "aria-label": "Árbol de archivos" },
      h("div", { class: "ide-arbol-cabeza" }, h("b", { texto: "Archivos" }),
        h("div", { class: "fila" },
          h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: "Archivo nuevo", "aria-label": "Archivo nuevo", onclick: () => s.nuevoArchivo().catch((e) => avisar(e.message, "mal")) }, icono("mas")),
          h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: "Carpeta nueva", "aria-label": "Carpeta nueva", onclick: () => s.nuevaCarpeta().catch((e) => avisar(e.message, "mal")) }, icono("carpeta")))),
      s.arbol);
  s.arbol.addEventListener("click", (e) => { if (e.target.closest(".es-archivo .ide-nodo-nombre")) s.ide.classList.remove("con-arbol"); });
  s.principal = h("section", { class: "ide-principal" },
      s.barraPestanas,
      h("div", { class: "ide-herramientas fila" },
        s.verArbol,
        boton("Guardar", () => s.guardar(), { clase: "primario pequeno", icono: "check", titulo: "Ctrl+S" }),
        s.botonGuardarTodo,
        boton("Buscar", () => { if (s.activa?.tipo === "archivo") s.editor.buscar(); }, { clase: "pequeno fantasma", titulo: "Ctrl+F · reemplazar: Ctrl+H" }),
        boton("Siguiente hueco", () => s.saltarAMarcador(), { clase: "pequeno fantasma", titulo: "Selecciona el siguiente {{…}} por rellenar" }),
        h("span", { class: "espacio" }),
        s.selPrevia,
        s.ampliar),
      s.trabajo, s.estado, s.problemas);
  s.divArbol = divisor(s.ide, "--ancho-arbol", "uxyn-editor-ancho-arbol", {
    minimo: 150, maximo: 480, inicial: 190, invertir: Boolean(s.arbolDerecha),
  });
  if (s.arbolDerecha) {
    s.ide.classList.add("ide-arbol-derecha");
    s.ide.append(s.principal, s.divArbol, s.lateral);
  } else {
    s.ide.append(s.lateral, s.divArbol, s.principal);
  }
  window.addEventListener("beforeunload", (e) => { if (s.ide.isConnected && s.haySinGuardar()) { e.preventDefault(); e.returnValue = ""; } });
  await s.cargarLista();
  s.inicial = PREFERIDOS.find((p) => s.rutas.includes(p)) || s.rutas[0];
  await s.refrescarErrores();
  if (s.inicial) await s.abrirArchivo(s.inicial);
    else s.mostrarActiva();
  return {
      nodo: s.ide,
      area: s.editor.area,
      editor: s.editor,
      rutaActual: () => (s.activa ? s.activa.rel : ""),
      abrirArchivo: (rel, opciones) => s.abrirArchivo(rel, opciones),
      abrirDiferencias: s.abrirDiferencias,
      recargar: s.recargar,
      haySinGuardar: s.haySinGuardar,
      guardar: s.guardar,
    };
}
