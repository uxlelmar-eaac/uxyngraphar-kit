// File explorer: shared editor state + installed family modules (tree, edit, util).

import { obtener, enviar } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { crearEditor, divisor } from "../code-editor.js";
import { t } from "../i18n/index.js";

export {
  PREFERIDOS,
  RE_ARCHIVO_LINEA,
  arbolDeRutas,
  tamanoLegible,
  vistaBinaria,
  erroresPorArchivo,
} from "./file-editor.steps.js";

export { visorBorradorWeb } from "./file-editor.viewer.js";

import { PREFERIDOS } from "./file-editor.steps.js";
import { instalar_arbol } from "./file-editor.tree.js";
import { instalar_edicion } from "./file-editor.edit.js";
import { instalar_util } from "./file-editor.util.js";

// `explorador`: legacy Spanish name still imported by unmigrated views.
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
      alGuardar: () => s.guardar().catch((e) => notify(e.message || String(e), "mal")),
      alCursor: () => s.pintarEstado(),
    });
  s.zonaDiff = h("div", { class: "ide-diff", hidden: true });
  s.vacio = h("div", { class: "ide-vacio tenue", text: t("fe.choose") });
  s.previa = h("div", { class: "ide-previa", "aria-label": t("fe.preview_aria"), hidden: true });
  s.arbol = h("ul", { class: "ide-arbol-lista", role: "tree", "aria-label": t("fe.tree_aria") });
  s.barraPestanas = h("div", { class: "ide-pestanas", role: "tablist", "aria-label": t("fe.tabs_aria") });
  s.problemas = h("details", { class: "ide-problemas" });
  s.selPrevia = h("select", { "aria-label": t("fe.preview_md"), class: "ide-sel-previa" },
      [["editor", "fe.mode.editor"], ["dividido", "fe.mode.split"], ["previa", "fe.mode.preview"]].map(([v, key]) => h("option", { value: v, text: t(key), selected: v === s.modoPrevia })));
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
  s.botonGuardarTodo = button(t("fe.save_all"), () => s.guardarTodo(), { class: "pequeno", icono: "check" });
  s.botonGuardarTodo.hidden = true;
  s.ide = h("div", { class: "ide" });
  s.ampliar = h("button", { type: "button", class: "boton pequeno fantasma ide-ampliar", "aria-pressed": "false", title: t("fe.expand_tip"), text: t("fe.expand") });
  s.ampliar.addEventListener("click", () => {
      const yes = !s.ide.classList.contains("ampliado");
      s.ide.classList.toggle("ampliado", yes);
      s.ampliar.textContent = yes ? t("fe.shrink") : t("fe.expand");
      s.ampliar.setAttribute("aria-pressed", String(yes));
      if (s.activa?.tipo === "archivo") s.editor.enfocar();
    });
  s.verArbol = button(t("fe.files"), () => s.ide.classList.toggle("con-arbol"), { class: "pequeno ide-ver-arbol", icono: "lista" });
  s.lateral = h("aside", { class: "ide-arbol", "aria-label": t("fe.tree_aria2") },
      h("div", { class: "ide-arbol-cabeza" }, h("b", { text: t("fe.files") }),
        h("div", { class: "fila" },
          h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: t("fe_tree.new_file"), "aria-label": t("fe_tree.new_file"), onclick: () => s.nuevoArchivo().catch((e) => notify(e.message, "mal")) }, icon("mas")),
          h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: t("fe_tree.new_folder"), "aria-label": t("fe_tree.new_folder"), onclick: () => s.nuevaCarpeta().catch((e) => notify(e.message, "mal")) }, icon("carpeta")))),
      s.arbol);
  s.arbol.addEventListener("click", (e) => { if (e.target.closest(".es-archivo .ide-nodo-nombre")) s.ide.classList.remove("con-arbol"); });
  s.principal = h("section", { class: "ide-principal" },
      s.barraPestanas,
      h("div", { class: "ide-herramientas fila" },
        s.verArbol,
        button(t("common.save"), () => s.guardar(), { class: "primario pequeno", icono: "check", titulo: "Ctrl+S" }),
        s.botonGuardarTodo,
        button(t("fe.search"), () => { if (s.activa?.tipo === "archivo") s.editor.buscar(); }, { class: "pequeno fantasma", titulo: t("fe.search_tip") }),
        button(t("fe.next_gap"), () => s.saltarAMarcador(), { class: "pequeno fantasma", titulo: t("fe.next_gap_tip") }),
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
