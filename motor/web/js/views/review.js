// File review embedded in Editor: layer-colored tree (Core, Standard, Common, Own), annotable reader
// (Add note / Highlight) and the Notes and highlights panel with prompt copy for local agents.

import { obtener, enviar } from "../api.js";
import { t } from "../i18n/index.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { arbolDeRutas } from "./file-editor.js";
import { CAPAS, WHAT_IS, capaDe, contarCapas } from "./system-structure.js";
import { tramos, ubicar, pedidoParaAgente } from "./text-annotations.js";

const ES_TEXTO = /\.(md|json|py|txt|ya?ml|toml|csv|sh)$/i;

function posicionEn(doc, node, offset) {
  const walk = document.createTreeWalker(doc, NodeFilter.SHOW_TEXT);
  let total = 0;
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    if (n === node) return total + offset;
    total += n.textContent.length;
  }
  const r = document.createRange();
  r.selectNodeContents(doc);
  r.setEnd(node, offset);
  return r.toString().length;
}

// `montarRevision`: legacy Spanish name still imported by editor.js until its next touch-up.
export async function montarRevision({ sistemaId, archivo }) {
  const id = String(sistemaId || "");
  if (!id) throw new Error(t("review.choose_system"));
  let paths = await obtener("/api/catalog/files", { id });
  let annotations = await obtener("/api/annotations", { id }).catch(() => []);
  const collapsed = new Set();
  let current = archivo && paths.includes(archivo) ? archivo
    : (["readme.uxyn.md", "sistema.uxyn.md", "sistema.uxyn.json"].find((r) => paths.includes(r)) || paths[0] || null);
  let text = "";
  let filter = "abiertas";

  const tree = h("ul", { class: "estructura-arbol", "aria-label": t("review.tree_aria") });
  const docHead = h("div", { class: "revision-doc-cabeza" });
  const doc = h("div", { class: "revision-doc", "aria-label": t("review.doc_aria"), tabindex: "0" });
  const side = h("div", { class: "revision-notas-lista" });
  const tabs = h("div", { class: "segmentado", role: "group", "aria-label": t("review.filter_aria") });
  const counter = h("span", { class: "insignia" });
  const menuSel = h("div", { class: "revision-menu", role: "toolbar", "aria-label": t("review.tools_aria"), hidden: true });
  const floatPanel = h("div", { class: "revision-flotante", hidden: true });

  const copyBtn = button(t("review.copy_agent"), copyPrompt, {
    class: "primario pequeno",
    icono: "copiar",
    titulo: t("review.copy_tip"),
  });

  async function copyPrompt() {
    const prompt = pedidoParaAgente(id, annotations);
    if (!prompt) { notify(t("review.no_annotations"), "mal"); return; }
    try {
      await navigator.clipboard.writeText(prompt);
      notify(t("review.copied"));
    } catch {
      notify(t("review.clipboard_fail"), "mal");
    }
  }

  const titleOf = (rel) => `${CAPAS[capaDe(rel)].nombre} \u00B7 ${WHAT_IS[rel] || rel}`;
  function legend() {
    const n = contarCapas(paths);
    return h("ul", { class: "capas-leyenda", "aria-label": t("review.layers_aria") },
      ...Object.entries(CAPAS).filter(([c]) => n[c]).map(([c, { nombre, que }]) =>
        h("li", { class: `capa-${c}`, title: que }, h("span", { class: "capa-punto", "aria-hidden": "true" }),
          h("span", { text: nombre }), h("span", { class: "tenue", text: String(n[c]) }))));
  }

  function renderTree() {
    const items = [];
    const total = (n) => n.archivos.length + [...n.carpetas.values()].reduce((s, c) => s + total(c), 0);
    const notesOf = (rel) => annotations.filter((a) => a.estado === "abierta" && (a.archivo === rel || a.archivo.startsWith(`${rel}/`))).length;
    const walk = (node, prefix, level) => {
      for (const rel of [...node.archivos].sort((a, b) => a.localeCompare(b))) {
        const n = notesOf(rel);
        items.push(h("li", {}, h("button", {
          type: "button", class: `estructura-nodo es-archivo capa-${capaDe(rel)}${rel === current ? " activo" : ""}`, style: `--nivel:${level}`,
          "aria-current": rel === current ? "true" : null, title: titleOf(rel), onclick: () => open(rel),
        }, h("span", { class: "estructura-flecha" }), icon("lista"), h("span", { class: "estructura-nombre", text: rel.split("/").pop() }),
        n ? h("span", { class: "contador contador-notas", text: String(n), title: t("review.open_annot", { count: n }) }) : null)));
      }
      for (const name of [...node.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefix ? `${prefix}/${name}` : name;
        const child = node.carpetas.get(name);
        const collapsedNow = collapsed.has(rel);
        items.push(h("li", {}, h("button", {
          type: "button", class: `estructura-nodo es-carpeta capa-${capaDe(rel)}`, style: `--nivel:${level}`, "aria-expanded": String(!collapsedNow),
          title: titleOf(rel), onclick: () => { if (collapsedNow) collapsed.delete(rel); else collapsed.add(rel); renderTree(); },
        }, h("span", { class: "estructura-flecha", text: collapsedNow ? "\u25B8" : "\u25BE" }), icon("carpeta"),
        h("span", { class: "estructura-nombre", text: `${name}/` }), h("span", { class: "contador", text: String(total(child)) }))));
        if (!collapsedNow) walk(child, rel, level + 1);
      }
    };
    walk(arbolDeRutas(paths), "", 0);
    clear(tree, items);
  }

  async function open(rel) {
    current = rel;
    closeMenus();
    renderTree();
    const layer = capaDe(rel);
    clear(docHead, h("span", { class: `capa-insignia capa-${layer}`, title: CAPAS[layer].que, text: CAPAS[layer].nombre }),
      h("code", { text: rel }), WHAT_IS[rel] ? h("span", { class: "tenue", text: WHAT_IS[rel] }) : null);
    if (!ES_TEXTO.test(rel)) {
      text = "";
      clear(doc, h("p", { class: "tenue", text: t("review.not_text") }));
      return;
    }
    clear(doc, h("p", { class: "tenue", text: t("common.loading") }));
    text = String((await obtener("/api/catalog/file", { id, rel }))?.contenido ?? "");
    renderDoc();
    doc.scrollTop = 0;
  }

  function renderDoc() {
    const ofFile = annotations.filter((a) => a.archivo === current && a.estado === "abierta");
    clear(doc, text ? tramos(text, ofFile).map((seg) => (seg.anotacion
      ? h("mark", { class: `marca marca-${seg.anotacion.tipo}`, "data-anotacion": seg.anotacion.id,
        title: seg.anotacion.tipo === "nota" ? t("review.note_title", { note: seg.anotacion.nota }) : t("review.highlight_title"),
        onclick: () => focusNote(seg.anotacion.id) }, seg.texto)
      : document.createTextNode(seg.texto)))
      : h("p", { class: "tenue", text: t("review.empty_file") }));
  }

  let choice = null;
  function closeMenus() {
    menuSel.hidden = true;
    floatPanel.hidden = true;
    choice = null;
  }
  function place(node, rect) {
    const box = page.getBoundingClientRect();
    node.style.top = `${Math.max(rect.top - box.top - 46, 4)}px`;
    node.style.left = `${Math.min(Math.max(rect.left - box.left, 4), Math.max(4, box.width - 360))}px`;
  }
  function onSelection() {
    const s = window.getSelection();
    if (!s || s.isCollapsed || !s.rangeCount || !text) { if (floatPanel.hidden) menuSel.hidden = true; return; }
    const r = s.getRangeAt(0);
    if (!doc.contains(r.startContainer) || !doc.contains(r.endContainer)) return;
    const start = posicionEn(doc, r.startContainer, r.startOffset);
    const end = posicionEn(doc, r.endContainer, r.endOffset);
    const cita = text.slice(start, end);
    if (!cita.trim()) return;
    choice = { inicio: start, fin: end, cita };
    floatPanel.hidden = true;
    menuSel.hidden = false;
    place(menuSel, r.getBoundingClientRect());
    menuSel.querySelector("button")?.focus({ preventScroll: true });
  }
  doc.addEventListener("mouseup", () => setTimeout(onSelection, 0));
  doc.addEventListener("keyup", (e) => { if (e.shiftKey) onSelection(); });
  const onEsc = (e) => { if (e.key === "Escape" && page.isConnected) closeMenus(); };
  document.addEventListener("keydown", onEsc);

  async function createAnnotation(tipo, nota = "") {
    if (!choice) return;
    const a = await enviar("/api/annotations/create", { id, archivo: current, tipo, cita: choice.cita, inicio: choice.inicio, fin: choice.fin, nota });
    annotations.push(a);
    window.getSelection()?.removeAllRanges();
    closeMenus();
    renderAll();
    notify(tipo === "nota" ? t("review.note_saved") : t("review.highlight_saved"));
  }

  function openFloat(...children) {
    const rect = menuSel.getBoundingClientRect();
    menuSel.hidden = true;
    clear(floatPanel, h("div", { class: "revision-flotante-cita", text: `\u00AB${choice.cita.length > 180 ? `${choice.cita.slice(0, 177)}...` : choice.cita}\u00BB` }), ...children);
    floatPanel.hidden = false;
    place(floatPanel, { top: rect.top + 46, left: rect.left });
    floatPanel.querySelector("textarea, input")?.focus();
  }

  function noteTool() {
    const area = h("textarea", { rows: 3, class: "breve", "aria-label": t("review.your_note"), placeholder: t("review.note_placeholder") });
    openFloat(area, h("div", { class: "fila" },
      button(t("review.save_note"), async () => {
        if (!area.value.trim()) { notify(t("review.need_note"), "mal"); return; }
        await createAnnotation("nota", area.value);
      }, { class: "primario pequeno" }),
      button(t("common.cancel"), closeMenus, { class: "fantasma pequeno" })));
  }

  clear(menuSel,
    button(t("review.add_note"), noteTool, { class: "pequeno", icono: "editar", titulo: t("review.note_tool_tip") }),
    button(t("review.highlight"), () => createAnnotation("resaltado"), { class: "pequeno", icono: "etiqueta", titulo: t("review.highlight_tip") }));

  function focusNote(aid) {
    const el = side.querySelector(`[data-anotacion="${aid}"]`);
    if (!el) return;
    el.scrollIntoView({ block: "nearest", behavior: "smooth" });
    el.classList.add("destacada");
    setTimeout(() => el.classList.remove("destacada"), 1200);
  }
  async function goTo(a) {
    if (a.archivo !== current) await open(a.archivo);
    const mark = doc.querySelector(`[data-anotacion="${a.id}"]`);
    if (mark) {
      mark.scrollIntoView({ block: "center", behavior: "smooth" });
      mark.classList.add("destacada");
      setTimeout(() => mark.classList.remove("destacada"), 1200);
    } else notify(t("review.gone"), "mal");
  }
  async function setStatus(a, estado) {
    Object.assign(a, await enviar("/api/annotations/update", { id, anotacion: a.id, estado }));
    renderAll();
  }
  async function removeNote(a) {
    await enviar("/api/annotations/delete", { id, anotacion: a.id });
    annotations = annotations.filter((x) => x.id !== a.id);
    renderAll();
  }
  function renderSide() {
    const open = annotations.filter((a) => a.estado === "abierta");
    const list = annotations.filter((a) => (filter === "abiertas" ? a.estado === "abierta" : a.estado === "resuelta"));
    counter.textContent = t("review.count_open", { count: open.length });
    copyBtn.disabled = !open.length;
    clear(tabs, [["abiertas", t("review.tab.open", { count: open.length })], ["resueltas", t("review.tab.resolved", { count: annotations.length - open.length })]].map(([v, label]) =>
      h("button", { type: "button", class: "segmento", "aria-pressed": String(filter === v), onclick: () => { filter = v; renderSide(); } }, label)));
    if (!list.length) {
      clear(side, h("p", { class: "tenue revision-vacio", text: filter === "abiertas"
        ? t("review.side_hint")
        : t("review.none_resolved") }));
      return;
    }
    clear(side, list.map((a) => {
      const lost = a.archivo === current && text && !ubicar(text, a);
      return h("article", { class: `revision-nota revision-nota-${a.tipo}`, "data-anotacion": a.id },
        h("div", { class: "fila separada" },
          h("span", { class: "revision-nota-tipo" }, icon(a.tipo === "nota" ? "editar" : "etiqueta"), a.tipo === "nota" ? t("review.type.nota") : t("review.type.resaltado")),
          h("button", { type: "button", class: "enlace revision-nota-archivo", text: a.archivo, onclick: () => goTo(a) })),
        h("button", { type: "button", class: "revision-nota-cita", onclick: () => goTo(a), text: `\u00AB${a.cita.length > 160 ? `${a.cita.slice(0, 157)}...` : a.cita}\u00BB` }),
        a.nota ? h("p", { class: "revision-nota-texto", text: a.nota }) : null,
        lost ? h("p", { class: "aviso-linea", text: t("review.text_changed") }) : null,
        h("div", { class: "fila" },
          a.estado === "abierta"
            ? button(t("review.resolve"), () => setStatus(a, "resuelta"), { class: "pequeno", icono: "check" })
            : button(t("review.reopen"), () => setStatus(a, "abierta"), { class: "pequeno", icono: "deshacer" }),
          button(t("flows_list.delete_yes"), () => removeNote(a), { class: "fantasma pequeno", icono: "basura" })));
    }));
  }

  function renderAll() {
    renderTree();
    renderDoc();
    renderSide();
  }

  const page = h("div", { class: "revision revision-embebida" },
    h("div", { class: "revision-cuerpo" },
      h("nav", { class: "revision-arbol", "aria-label": t("review.files_aria") }, legend(), tree),
      h("section", { class: "revision-centro", "aria-label": t("review.center_aria") }, docHead, doc,
        h("p", { class: "tenue revision-pista", text: t("review.select_hint") })),
      h("aside", { class: "revision-notas", "aria-label": t("review.side_aria") },
        h("div", { class: "fila separada" }, h("h2", { text: t("review.notes_title") }), counter),
        copyBtn,
        tabs, side)),
    menuSel, floatPanel);

  page.addEventListener("mousedown", (e) => {
    if (!menuSel.contains(e.target) && !floatPanel.contains(e.target) && !doc.contains(e.target)) closeMenus();
  });

  renderSide();
  if (current) await open(current);
  else clear(doc, h("p", { class: "tenue", text: t("review.no_files") }));

  return {
    nodo: page,
    parar: () => document.removeEventListener("keydown", onEsc),
  };
}

/** Compat: #/revision?id=... redirects to Editor in Review mode. */
export async function vista(params, { ir: go }) {
  const id = String(params.id || "");
  if (!id) throw new Error(t("review.missing_id"));
  const target = { sistema: id, vista: "revisar" };
  if (params.archivo) target.archivo = params.archivo;
  setTimeout(() => go("editor", target), 0);
  return h("p", { class: "tenue", text: t("review.opening") });
}
