// Import a system without losing anything (1.5.26): a drop zone for a .zip, loose files or a whole folder,
// a preview of how it adapts to the full skeleton and the final summary (what was placed, what the base added,
// what was kept as it is). The panel server does the work: POST /api/catalog/import.

import { post } from "../api.js";
import { h, clear, button, icon, notify, dialog } from "../ui.js";
import { t } from "../i18n/index.js";

const MAX_BYTES = 20 * 1024 * 1024;

const toBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(String(reader.result).split(",", 2)[1] || "");
  reader.onerror = () => reject(reader.error || new Error(t("import.error.read", { name: file.name })));
  reader.readAsDataURL(file);
});

/** Files from a "drop", walking into folders: [{ file, path }]. */
async function dropFiles(dt) {
  const out = [];
  const entries = [...(dt.items || [])].map((i) => i.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.length) return [...(dt.files || [])].map((file) => ({ archivo: file, ruta: file.name }));
  const readEntry = async (e, prefix) => {
    if (e.isFile) {
      const file = await new Promise((ok, fail) => e.file(ok, fail));
      out.push({ archivo: file, ruta: `${prefix}${e.name}` });
    } else if (e.isDirectory) {
      const reader = e.createReader();
      let batch;
      do {
        batch = await new Promise((ok, fail) => reader.readEntries(ok, fail));
        for (const child of batch) await readEntry(child, `${prefix}${e.name}/`);
      } while (batch.length);
    }
  };
  for (const e of entries) await readEntry(e, "");
  return out;
}

/** Request body for the server from what was picked: a single .zip, or the file list. */
export async function importPayload(picked) {
  const total = picked.reduce((s, x) => s + x.archivo.size, 0);
  if (!picked.length) throw new Error(t("import.error.empty"));
  if (total > MAX_BYTES) throw new Error(t("import.error.too_big"));
  if (picked.length === 1 && /\.zip$/i.test(picked[0].archivo.name)) {
    return { zip: await toBase64(picked[0].archivo), nombre: picked[0].archivo.name };
  }
  const archivos = [];
  for (const x of picked) archivos.push({ ruta: x.ruta, datos: await toBase64(x.archivo) });
  const root = picked[0].ruta.includes("/") ? picked[0].ruta.split("/")[0] : "";
  return { archivos, nombre: root };
}

/** One section of the summary. */
function section(title, items, { cls = "", emptyText = "", paint } = {}) {
  return h("details", { class: `resumen-import-seccion ${cls}`.trim(), open: items.length > 0 && items.length <= 12 },
    h("summary", {}, h("span", { class: "resumen-import-titulo", text: title }), h("span", { class: "insignia", text: String(items.length) })),
    items.length ? h("ul", { class: "resumen-import-lista" }, items.map(paint)) : h("p", { class: "tenue", text: emptyText }));
}

const moveRow = (x) => h("li", {}, h("code", { text: x.de }), x.de !== x.a ? [t("import.arrow"), h("code", { text: x.a })] : null,
  x.motivo ? h("span", { class: "tenue", text: `${t("import.reason_prefix")}${x.motivo}` }) : null);

/** The summary of an import (or of its preview). */
export function importSummary(r) {
  const pending = (r.errores || []).length;
  return h("div", { class: "resumen-import pila" },
    h("div", { class: "resumen-import-cifras" },
      h("div", { class: "cifra-mini" }, h("b", { text: String((r.mapeados || []).length + (r.fusionados || []).length) }), h("span", { text: t("import.placed") })),
      h("div", { class: "cifra-mini" }, h("b", { text: String((r.conservados || []).length) }), h("span", { text: t("import.kept") })),
      h("div", { class: "cifra-mini" }, h("b", { text: String((r.de_la_base || []).length) }), h("span", { text: t("import.from_base") })),
      h("div", { class: "cifra-mini" }, h("b", { text: String(r.total_importados ?? "") }), h("span", { text: t("import.yours_total") }))),
    section(t("import.section.placed"), r.mapeados || [], { emptyText: t("import.section.placed_empty"), paint: moveRow }),
    section(t("import.section.merged"), r.fusionados || [], { emptyText: t("import.section.merged_empty"), paint: moveRow }),
    section(t("import.section.kept"), r.conservados || [], { emptyText: "\u2014", paint: moveRow }),
    section(t("import.section.base"), r.de_la_base || [], { cls: "base", emptyText: t("import.section.base_empty"), paint: (x) => h("li", {}, h("code", { text: x })) }),
    (r.renombrados || []).length ? section(t("import.section.renamed"), r.renombrados, { paint: moveRow }) : null,
    (r.ignorados || []).length ? section(t("import.section.ignored"), r.ignorados, { paint: (x) => h("li", {}, h("code", { text: x })) }) : null,
    (r.avisos || []).length ? h("ul", { class: "banda aviso resumen-import-avisos" }, r.avisos.map((a) => h("li", { text: a }))) : null,
    pending ? h("p", { class: "tenue", text: t("import.pending", { count: pending }) }) : null);
}

/** "Upload zip or files" mode of the creation wizard. Returns { node, create() }. */
export function importMode() {
  let picked = [];
  let preview = null;
  const id = h("input", { type: "text", placeholder: t("import.id_placeholder"), "aria-label": t("import.id_label") });
  const list = h("div", { class: "zona-soltar-lista tenue", "aria-live": "polite" });
  const result = h("div", { class: "resumen-import-previa" });
  const fileInput = h("input", { type: "file", multiple: true, hidden: true, accept: "*/*" });
  const folderInput = h("input", { type: "file", multiple: true, hidden: true, webkitdirectory: "" });
  const renderList = () => {
    if (!picked.length) { clear(list, t("import.nothing")); return; }
    const total = picked.reduce((s, x) => s + x.archivo.size, 0);
    const sample = picked.slice(0, 6).map((x) => x.ruta).join(", ");
    clear(list, h("b", { text: t("import.file_count", { count: picked.length }) }), t("import.kb_line", { kb: (total / 1024).toFixed(0), sample: sample, more: picked.length > 6 ? "\u2026" : "" }));
  };
  const setFiles = async (fresh) => {
    picked = fresh;
    preview = null;
    renderList();
    clear(result);
    if (picked.length) await checkPreview().catch((e) => clear(result, h("p", { class: "banda mal", text: e.message || String(e) })));
  };
  fileInput.addEventListener("change", () => setFiles([...fileInput.files].map((file) => ({ archivo: file, ruta: file.name }))));
  folderInput.addEventListener("change", () => setFiles([...folderInput.files].map((file) => ({ archivo: file, ruta: file.webkitRelativePath || file.name }))));
  const zone = h("div", { class: "zona-soltar", tabindex: "0", role: "button", "aria-label": t("import.zone_aria") },
    h("span", { class: "zona-soltar-icono", "aria-hidden": "true" }, icon("subirArchivo")),
    h("b", { text: t("import.zone_title") }),
    h("span", { class: "tenue", text: t("import.zone_hint") }),
    h("div", { class: "fila vacio-acciones" },
      button(t("import.pick_files"), () => fileInput.click(), { class: "pequeno", icono: "zip" }),
      button(t("import.pick_folder"), () => folderInput.click(), { class: "pequeno", icono: "carpeta" })),
    fileInput, folderInput);
  zone.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target === zone) { e.preventDefault(); fileInput.click(); } });
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("encima"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("encima"));
  zone.addEventListener("drop", async (e) => {
    e.preventDefault();
    zone.classList.remove("encima");
    await setFiles(await dropFiles(e.dataTransfer));
  });
  async function checkPreview() {
    clear(result, h("div", { class: "cargando" }, h("div", { class: "giro" }), t("import.preview_loading")));
    const body = await importPayload(picked);
    preview = await post("/api/catalog/import", { ...body, id: id.value.trim(), aplicar: false });
    if (!id.value.trim()) id.placeholder = preview.id;
    clear(result, h("p", {}, h("b", { text: t("import.preview_title", { id: preview.id }) }), h("span", { class: "tenue", text: t("import.preview_note") })), importSummary(preview));
  }
  const node = h("div", { class: "pila modo-importar" }, zone, list,
    h("label", { class: "campo" }, t("import.id_label"), id), result);
  async function create() {
    const body = await importPayload(picked);
    const r = await post("/api/catalog/import", { ...body, id: id.value.trim(), aplicar: true });
    setTimeout(() => dialog({ title: t("import.created_title", { id: r.id }), content: importSummary(r), cancel: t("common.close") }), 60);
    notify(t("import.created_notice", { id: r.id, count: r.total_importados }));
    return r.id;
  }
  const hasAny = () => picked.length > 0;
  return {
    node,
    create,
    // Legacy Spanish keys still read by unmigrated views.
    nodo: node,
    crear: create,
    hayAlgo: hasAny,
  };
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { importMode as modoImportar, importPayload as cuerpoImportacion, importSummary as resumenImportacion };
