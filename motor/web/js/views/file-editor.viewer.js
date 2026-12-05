/** file-editor.viewer - read-only viewer of a web draft. */
import { obtener } from "../api.js";
import { h, clear, button, icon } from "../ui.js";
import { arbolDeRutas } from "./file-editor.steps.js";
import { t } from "../i18n/index.js";


export async function visorBorradorWeb(slug, { alTraer = null } = {}) {
  const body = h("div", { class: "ide visor-web" }, h("div", { class: "cargando" }, h("div", { class: "giro" }), t("fe_viewer.reading")));
  let data;
  try {
    data = await obtener("/api/creator/draft", { slug });
  } catch (e) {
    clear(body, h("p", { class: "tenue", text: t("fe_viewer.read_error", { error: e.message || e }) }));
    return body;
  }
  const paths = data.rutas || Object.keys(data.archivos || {}).sort();
  const collapsed = new Set();
  let active = paths.find((r) => r === "sistema.uxyn.md") || paths[0] || null;
  const tree = h("ul", { class: "ide-arbol-lista", role: "tree", "aria-label": t("fe_viewer.tree_aria", { slug: slug }) });
  const viewer = h("div", { class: "visor-web-contenido" });
  const render = () => {
    const items = [];
    const walk = (node, prefix, level) => {
      for (const name of [...node.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefix ? `${prefix}/${name}` : name;
        items.push(h("li", { role: "treeitem", class: "ide-nodo es-carpeta", "aria-expanded": String(!collapsed.has(rel)) },
          h("div", { class: "ide-nodo-fila", style: `--nivel:${level}` },
            h("button", { type: "button", class: "ide-nodo-nombre", onclick: () => { if (collapsed.has(rel)) collapsed.delete(rel); else collapsed.add(rel); render(); } },
              h("span", { class: "ide-flecha", text: collapsed.has(rel) ? "\u25B8" : "\u25BE" }), icon("carpeta"), h("span", { class: "ide-nodo-texto", text: name })))));
        if (!collapsed.has(rel)) walk(node.carpetas.get(name), rel, level + 1);
      }
      for (const rel of [...node.archivos].sort((a, b) => a.localeCompare(b))) {
        items.push(h("li", { role: "treeitem", class: `ide-nodo es-archivo${rel === active ? " activo" : ""}` },
          h("div", { class: "ide-nodo-fila", style: `--nivel:${level}` },
            h("button", { type: "button", class: "ide-nodo-nombre", title: rel, onclick: () => { active = rel; render(); } },
              h("span", { class: "ide-flecha" }), icon("lista"), h("span", { class: "ide-nodo-texto", text: rel.split("/").pop() })))));
      }
    };
    walk(arbolDeRutas(paths), "", 0);
    clear(tree, items.length ? items : h("li", { class: "tenue", text: t("fe_viewer.no_files") }));
    clear(viewer, active
      ? [h("div", { class: "fila separada ide-diff-cabeza" }, h("b", { text: active }), h("span", { class: "insignia", text: t("fe_viewer.read_only") })),
        h("pre", { class: "visor-web-texto", tabindex: "0", text: data.archivos[active] ?? "" })]
      : h("p", { class: "tenue", text: t("fe_viewer.pick") }));
  };
  render();
  clear(body,
    h("div", { class: "visor-web-cabeza fila separada" },
      h("div", {}, h("b", { text: t("fe_viewer.web_files", { count: paths.length }) }),
        h("div", { class: "tenue", text: t("fe_viewer.web_note", { rev: data.revision }) })),
      alTraer ? button(t("fe_viewer.bring"), alTraer, { class: "primario pequeno", icono: "descargar" }) : null),
    h("div", { class: "visor-web-cuerpo" }, h("div", { class: "ide-arbol" }, tree), viewer));
  return body;
}
