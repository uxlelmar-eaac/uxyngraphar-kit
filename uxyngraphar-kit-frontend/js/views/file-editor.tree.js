/** file-editor.tree - installs the file tree and file/folder operations on the shared editor state.
 * The `s.*` members are the file-editor family state contract (set in file-editor.js). */
import { obtener, enviar } from "../api.js";
import { h, clear, notify, confirm, askFor, icon, menu } from "../ui.js";
import { lenguajeDe } from "../code-editor.js";
import { PREFERIDOS, arbolDeRutas } from "./file-editor.steps.js";
import { CAPAS, WHAT_IS, capaDe } from "./system-structure.js";
import { t } from "../i18n/index.js";

export function instalar_arbol(s) {

const sucia = (p) => p.tipo === "archivo" && p.enDisco !== null && p.texto !== p.enDisco;
  s.sucia = sucia;

const haySinGuardar = () => s.pestanas.some(s.sucia);
  s.haySinGuardar = haySinGuardar;

async function cargarLista() {
    s.rutas = await obtener("/api/catalog/files", { id: s.id });
    for (const v of [...s.virtuales]) if (s.rutas.some((r) => r.startsWith(`${v}/`))) s.virtuales.delete(v);
  }
  s.cargarLista = cargarLista;

function guardarPlegadas() { try { localStorage.setItem(s.claveArbol, JSON.stringify([...s.plegadas])); } catch { /* */ } }
  s.guardarPlegadas = guardarPlegadas;

function fila({ rel, nombre: name, carpeta: folder, nivel: level }) {
    const errs = folder ? [...s.errores.mapa.keys()].filter((r) => r.startsWith(`${rel}/`)).length : (s.errores.mapa.get(rel) || []).length;
    const open = !folder && s.pestanas.some((p) => p.tipo === "archivo" && p.rel === rel);
    const layer = capaDe(rel);
    const tip = `${CAPAS[layer]?.nombre || ""} \u00B7 ${WHAT_IS[rel] || rel}`;
    const el = h("li", { role: "treeitem", class: `ide-nodo ${folder ? "es-carpeta" : "es-archivo"} capa-${layer}${s.activa?.rel === rel && s.activa?.tipo === "archivo" ? " activo" : ""}`,
      "data-rel": rel, "aria-expanded": folder ? String(!s.plegadas.has(rel)) : null },
    h("div", { class: "ide-nodo-fila", style: `--nivel:${level}` },
      h("button", { type: "button", class: "ide-nodo-nombre", title: tip,
        onclick: () => {
          if (folder) { if (s.plegadas.has(rel)) s.plegadas.delete(rel); else s.plegadas.add(rel); s.guardarPlegadas(); s.pintarArbol(); }
          else s.abrirArchivo(rel).catch((e) => notify(e.message || String(e), "mal"));
        } },
      folder ? h("span", { class: "ide-flecha", text: s.plegadas.has(rel) ? "\u25B8" : "\u25BE" }) : h("span", { class: "ide-flecha" }),
      h("span", { class: "ide-capa-punto", "aria-hidden": "true" }),
      icon(folder ? "carpeta" : "lista"), h("span", { class: "ide-nodo-texto", text: name }),
      open && s.pestanas.some((p) => p.rel === rel && s.sucia(p)) ? h("span", { class: "punto-sucio", title: t("fe_tree.dirty"), text: "\u25CF" }) : null,
      errs ? h("span", { class: "ide-err", title: t("fe_tree.errs_title", { count: errs }), text: String(errs) }) : null),
    h("button", { type: "button", class: "boton fantasma pequeno solo-icono ide-nodo-menu", "aria-haspopup": "menu", title: t("projects.state.options_of", { name: name }), "aria-label": t("projects.state.options_of", { name: name }),
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, folder ? s.opcionesCarpeta(rel) : s.opcionesArchivo(rel)); } }, icon("puntos"))));
    return el;
  }
  s.fila = fila;

function pintarArbol() {
    const items = [];
    const walk = (node, prefix, level) => {
      for (const name of [...node.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefix ? `${prefix}/${name}` : name;
        items.push(s.fila({ rel, nombre: name, carpeta: true, nivel: level }));
        if (!s.plegadas.has(rel)) walk(node.carpetas.get(name), rel, level + 1);
      }
      const order = (r) => { const i = PREFERIDOS.indexOf(r); return i < 0 ? 99 : i; };
      for (const rel of [...node.archivos].sort((a, b) => order(a) - order(b) || a.localeCompare(b))) {
        items.push(s.fila({ rel, nombre: rel.split("/").pop(), carpeta: false, nivel: level }));
      }
    };
    walk(arbolDeRutas(s.rutas, [...s.virtuales]), "", 0);
    clear(s.arbol, items.length ? items : h("li", { class: "tenue", text: t("fe_tree.no_files") }));
  }
  s.pintarArbol = pintarArbol;

const opcionesArchivo = (rel) => [
    { text: t("fe_tree.open"), icono: "editar", accion: () => s.abrirArchivo(rel) },
    { text: t("fe_tree.rename_move"), icono: "editar", accion: () => s.renombrar(rel, false).catch((e) => notify(e.message, "mal")) },
    { text: t("projects.menu.copy_path"), icono: "copiar", accion: () => navigator.clipboard?.writeText(rel).then(() => notify(t("options.path_copied"))) },
    "-",
    { text: t("fe_tree.delete"), icono: "basura", danger: true, accion: () => s.borrar(rel, false).catch((e) => notify(e.message, "mal")) },
  ];
  s.opcionesArchivo = opcionesArchivo;

const opcionesCarpeta = (rel) => [
    { text: t("fe_tree.new_file_here"), icono: "mas", accion: () => s.nuevoArchivo(rel).catch((e) => notify(e.message, "mal")) },
    { text: t("fe_tree.new_folder_here"), icono: "carpeta", accion: () => s.nuevaCarpeta(rel).catch((e) => notify(e.message, "mal")) },
    { text: t("fe_tree.rename_move"), icono: "editar", accion: () => s.renombrar(rel, true).catch((e) => notify(e.message, "mal")) },
    "-",
    { text: t("fe_tree.delete_folder"), icono: "basura", danger: true, accion: () => s.borrar(rel, true).catch((e) => notify(e.message, "mal")) },
  ];
  s.opcionesCarpeta = opcionesCarpeta;

const limpiar = (r) => String(r || "").trim().replace(/^\/+|\/+$/g, "");
  s.limpiar = limpiar;

async function nuevoArchivo(carpeta = "") {
    const r = await askFor({ title: t("fe_tree.new_file"), description: t("fe_tree.new_file_exp"),
      fields: [{ nombre: "rel", etiqueta: t("fe_tree.path_label"), valor: carpeta ? `${carpeta}/` : "" }], si: t("fe_tree.create") });
    const rel = s.limpiar(r?.rel);
    if (!rel || rel.endsWith("/")) return;
    if (s.rutas.includes(rel)) return s.abrirArchivo(rel);
    const initial = rel.endsWith(".md") ? `# ${rel.split("/").pop().replace(/\.md$/, "")}\n` : rel.endsWith(".json") ? "{}\n" : "";
    await enviar("/api/catalog/file", { id: s.id, rel, contenido: initial });
    await s.cargarLista();
    await s.abrirArchivo(rel);
    await s.refrescarErrores();
    await s.alCambiarArchivos();
  }
  s.nuevoArchivo = nuevoArchivo;

async function nuevaCarpeta(padre = "") {
    const r = await askFor({ title: t("fe_tree.new_folder"), description: t("fe_tree.new_folder_exp"),
      fields: [{ nombre: "nombre", etiqueta: t("flow_tab.name"), valor: padre ? `${padre}/` : "" }], si: t("fe_tree.create") });
    const rel = s.limpiar(r?.nombre);
    if (!rel) return;
    if (!/^[\w./-]+$/.test(rel)) throw new Error(t("fe_tree.bad_folder_name"));
    s.virtuales.add(rel);
    s.plegadas.delete(rel);
    s.pintarArbol();
  }
  s.nuevaCarpeta = nuevaCarpeta;

async function renombrar(rel, carpeta) {
    if (carpeta && s.virtuales.has(rel) && !s.rutas.some((r) => r.startsWith(`${rel}/`))) {
      const r = await askFor({ title: t("fe_tree.rename_folder"), fields: [{ nombre: "a", etiqueta: t("fe_tree.new_name"), valor: rel }], si: t("fe_tree.rename") });
      const a = s.limpiar(r?.a);
      if (a && a !== rel) { s.virtuales.delete(rel); s.virtuales.add(a); s.pintarArbol(); }
      return;
    }
    const affected = s.pestanas.filter((p) => p.tipo === "archivo" && (p.rel === rel || p.rel.startsWith(`${rel}/`)));
    if (affected.some(s.sucia)) throw new Error(t("fe_tree.save_first"));
    const r = await askFor({ title: carpeta ? t("fe_tree.rename_folder2") : t("fe_tree.rename_file"),
      description: t("fe_tree.rename_exp"), fields: [{ nombre: "a", etiqueta: t("fe_tree.new_path"), valor: rel }], si: t("fe_tree.rename") });
    const a = s.limpiar(r?.a);
    if (!a || a === rel) return;
    const hecho = await enviar("/api/catalog/file/rename", { id: s.id, de: rel, a });
    for (const p of affected) { p.rel = a + p.rel.slice(rel.length); p.clave = `archivo:${p.rel}`; p.lenguaje = lenguajeDe(p.rel); }
    await s.cargarLista();
    s.mostrarActiva();
    s.pintarPestanas();
    await s.refrescarErrores(hecho.errores);
    notify(t("fe_tree.moved", { from: rel, to: a }));
    await s.alCambiarArchivos();
  }
  s.renombrar = renombrar;

async function borrar(rel, carpeta) {
    if (carpeta && s.virtuales.has(rel) && !s.rutas.some((r) => r.startsWith(`${rel}/`))) { s.virtuales.delete(rel); s.pintarArbol(); return; }
    const inside = carpeta ? s.rutas.filter((r) => r.startsWith(`${rel}/`)) : [rel];
    const ok = await confirm({ title: carpeta ? t("fe_tree.delete_title_folder", { rel: rel }) : t("fe_tree.delete_title_file", { rel: rel }), danger: true, yes: t("flows_list.delete_yes"),
      text: carpeta ? t("fe_tree.delete_folder_text", { count: inside.length, list: inside.slice(0, 6).join(", ") + (inside.length > 6 ? "\u2026" : "") }) : t("fe_tree.delete_file_text") });
    if (!ok) return;
    const hecho = await enviar("/api/catalog/file/delete", { id: s.id, rel, ...(carpeta ? { carpeta: true } : {}) });
    for (const p of [...s.pestanas]) if (p.tipo === "archivo" && inside.includes(p.rel)) s.quitarPestana(p);
    await s.cargarLista();
    s.pintarPestanas();
    await s.refrescarErrores(hecho.errores);
    s.mostrarActiva();
    notify(carpeta ? t("fe_tree.folder_deleted", { rel: rel }) : t("fe_tree.file_deleted", { rel: rel }));
    await s.alCambiarArchivos();
  }
  s.borrar = borrar;

function guardarEstadoActiva() {
    if (s.activa?.tipo === "archivo") { s.activa.texto = s.editor.valor(); s.activa.vista = s.editor.estado(); }
  }
  s.guardarEstadoActiva = guardarEstadoActiva;

async function abrirArchivo(rel, { linea = null } = {}) {
    let p = s.pestanas.find((x) => (x.tipo === "archivo" || x.tipo === "binario") && x.rel === rel);
    if (!p) {
      const r = await obtener("/api/catalog/file", { id: s.id, rel });
      if (r.binario) {
        p = { clave: `binario:${rel}`, tipo: "binario", rel, info: r };
      } else {
        p = { clave: `archivo:${rel}`, tipo: "archivo", rel, texto: r.contenido, enDisco: r.contenido, lenguaje: lenguajeDe(rel), vista: null, nota: "" };
      }
      s.pestanas.push(p);
    }
    s.activar(p);
    if (linea) s.editor.irALinea(linea);
    return p;
  }
  s.abrirArchivo = abrirArchivo;
}
