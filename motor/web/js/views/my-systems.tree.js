// Folder tree in My systems.

import { h, clear, icon, menu } from "../ui.js";
import { ROOT_ID, ALL_ID, TRASH_ID, iconButton, savePrefs } from "./my-systems.prefs.js";
import { folderMenu } from "./my-systems.actions.js";
import { t } from "../i18n/index.js";

export function createSystemsTree(ctx) {
  const {
    data, pref, getActive, setActive, picked, render,
    childrenOf, countIn, droppable, draggable, acceptsInFolder, dropInFolder,
    dialogs, folderById,
  } = ctx;

  const tree = h("nav", { class: "arbol-carpetas", "aria-label": t("my_systems.tree.aria") });

  function node({ id, name, icon: iconName, count, drop, extra, level = 0, folderObj = null, collapsible = false }) {
    const collapsed = folderObj && pref.plegadas.includes(folderObj.id);
    const row = h("div", { class: `nodo-carpeta ${getActive() === id ? "activo" : ""}`, style: `--nivel:${level}`, "data-carpeta": id },
      collapsible ? h("button", { type: "button", class: "nodo-plegar", "aria-label": collapsed ? t("my_systems.tree.open_aria", { name: name }) : t("my_systems.tree.collapse_aria", { name: name }), "aria-expanded": String(!collapsed),
        onclick: () => { pref.plegadas = collapsed ? pref.plegadas.filter((x) => x !== folderObj.id) : [...pref.plegadas, folderObj.id]; savePrefs(pref); render(); } },
        h("span", { class: `chevron ${collapsed ? "plegado" : ""}` }, icon("abajo"))) : h("span", { class: "nodo-hueco" }),
      h("button", { type: "button", class: "nodo-ir", "aria-current": getActive() === id ? "true" : null, onclick: () => select(id) },
        icon(iconName), h("span", { class: "nodo-nombre", text: name }), count !== undefined ? h("span", { class: "contador", text: String(count) }) : null),
      extra || null);
    if (drop) droppable(row, drop.accepts, drop.onDrop);
    if (folderObj) draggable(row, "carpeta", folderObj.id);
    return row;
  }

  function select(id) {
    setActive(id);
    pref.carpeta = id;
    savePrefs(pref);
    picked.clear();
    render();
  }

  function renderTree() {
    const rows = [
      node({ id: ALL_ID, name: t("my_systems.tree.all"), icon: "lista", count: data.sistemas.length }),
      node({ id: ROOT_ID, name: t("projects.folder.none"), icon: "proyectos", count: countIn(null), drop: { accepts: acceptsInFolder(null), onDrop: dropInFolder(null) } }),
    ];
    const walk = (parent, level) => {
      for (const c of childrenOf(parent)) {
        const hasChildren = childrenOf(c.id).length > 0;
        rows.push(node({ id: c.id, name: c.nombre, icon: "carpeta", count: countIn(c.id), level, folderObj: c, collapsible: hasChildren,
          drop: { accepts: acceptsInFolder(c.id), onDrop: dropInFolder(c.id) },
          extra: iconButton("puntos", t("projects.folder.options_of", { name: c.nombre }), (b) => menu(b, folderMenu(dialogs, c))) }));
        if (hasChildren && !pref.plegadas.includes(c.id)) walk(c.id, level + 1);
      }
    };
    walk(null, 1);
    rows.push(h("hr", {}), node({ id: TRASH_ID, name: t("my_systems.trash"), icon: "basura", count: data.papelera }));
    const hideBtn = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono arbol-plegar-btn",
      title: t("my_systems.tree.hide"),
      "aria-label": t("my_systems.tree.hide"),
      onclick: () => toggleTree(true),
    }, icon("siguiente"));
    clear(tree, h("div", { class: "arbol-cabeza" },
      h("b", { text: t("my_systems.tree.title") }),
      h("div", { class: "arbol-cabeza-acciones" },
        iconButton("mas", t("projects.new_folder"), () => dialogs.newFolder(folderById(getActive()) ? getActive() : null)),
        hideBtn)), rows);
  }

  let toggleTree = () => {};

  return { arbol: tree, pintarArbol: renderTree, elegir: select, bindAlternarArbol: (fn) => { toggleTree = fn; } };
}
