/** file-editor.steps - preferred order, path tree, readable sizes, binary view and per-file errors. */
import { h, icon } from "../ui.js";
import { t } from "../i18n/index.js";

export const PREFERIDOS = ["sistema.uxyn.md", "readme.uxyn.md", "sistema.uxyn.json"];

export const RE_ARCHIVO_LINEA = /([\w./-]+\.(?:md|json|py|ya?ml|sh|txt))(?::(\d+))?/;

export function arbolDeRutas(paths, extras = []) {
  const root = { carpetas: new Map(), archivos: [] };
  const folderOf = (parts) => {
    let node = root;
    for (const p of parts) {
      if (!node.carpetas.has(p)) node.carpetas.set(p, { carpetas: new Map(), archivos: [] });
      node = node.carpetas.get(p);
    }
    return node;
  };
  for (const c of extras) folderOf(c.split("/").filter(Boolean));
  for (const r of paths) {
    const parts = r.split("/");
    folderOf(parts.slice(0, -1)).archivos.push(r);
  }
  return root;
}

export function tamanoLegible(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1).replace(".", ",")} KB`;
  return `${(n / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

export function vistaBinaria(rel, info) {
  const name = rel.split("/").pop();
  return h("div", { class: "ide-binario-cuerpo" },
    info.datos
      ? h("img", { class: "ide-binario-imagen", src: `data:${info.tipo};base64,${info.datos}`, alt: t("fe_steps.preview_of", { name: name }) })
      : h("div", { class: "ide-binario-icono" }, icon("lista")),
    h("p", {}, h("b", { text: name })),
    h("p", { class: "tenue", text: t("fe_steps.binary_note", { tipo: info.tipo, size: tamanoLegible(info.tamano) }) }));
}

export function erroresPorArchivo(pending, paths) {
  const map = new Map();
  const general = [];
  const put = (rel, line, text) => { if (!map.has(rel)) map.set(rel, []); map.get(rel).push({ linea: line, texto: text }); };
  for (const m of pending?.marcadores || []) put(m.archivo, m.linea, t("fe_steps.gap", { marker: m.marcador }));
  for (const e of pending?.errores || []) {
    if (/marcadores sin rellenar/.test(e)) continue;   // already listed per line
    const m = RE_ARCHIVO_LINEA.exec(e);
    const rel = m && paths.find((r) => r === m[1] || r.endsWith(`/${m[1]}`));
    if (rel) put(rel, m[2] ? Number(m[2]) : null, e);
    else general.push(e);
  }
  return { mapa: map, generales: general };
}
