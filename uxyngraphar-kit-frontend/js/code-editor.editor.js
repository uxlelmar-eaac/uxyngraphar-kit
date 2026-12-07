import { highlight } from "./code-editor.js";
import { h, icon } from "./ui.js";
import { t } from "./i18n/index.js";


export function createEditor({ alCambiar = () => {}, alGuardar = () => {}, alCursor = () => {}, etiqueta = t("ec.aria_default") } = {}) {
  const area = h("textarea", {
    class: "ec-texto", spellcheck: "false", autocapitalize: "off", autocomplete: "off",
    "aria-label": etiqueta, wrap: "soft", rows: "1", cols: "1",
  });
  area.style.whiteSpace = "pre-wrap";
  area.style.overflowWrap = "anywhere";
  area.style.wordBreak = "break-word";
  const layer = h("pre", { class: "ec-capa", "aria-hidden": "true" });
  const numbers = h("div", { class: "ec-numeros", "aria-hidden": "true" });
  const textZone = h("div", { class: "ec-zona" }, layer, area);
  let lenguaje = "texto";
  let marcas = new Map();
  let pending = 0;
  let paintedLines = -1;
  let escaped = false;
  let measurer = null;

  function textWidth() {
    const cs = getComputedStyle(area);
    return Math.max(40, area.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0));
  }
  function ensureMeasurer() {
    if (measurer?.isConnected) return measurer;
    measurer = document.createElement("div");
    measurer.className = "ec-medidor";
    measurer.setAttribute("aria-hidden", "true");
    document.body.append(measurer);
    return measurer;
  }
  function lineHeights(lineas) {
    const cs = getComputedStyle(area);
    const m = ensureMeasurer();
    m.style.font = cs.font;
    m.style.lineHeight = cs.lineHeight;
    m.style.letterSpacing = cs.letterSpacing;
    m.style.tabSize = cs.tabSize;
    m.style.width = `${textWidth()}px`;
    const base = parseFloat(cs.lineHeight) || 20;
    return lineas.map((l) => {
      m.textContent = l.length ? l : " ";
      return Math.max(base, m.offsetHeight || base);
    });
  }
  function paintNumbers() {
    const lineas = area.value.split("\n");
    const n = lineas.length;
    const heights = lineHeights(lineas);
    paintedLines = n;
    const frag = document.createDocumentFragment();
    for (let i = 1; i <= n; i++) {
      const msg = marcas.get(i);
      const node = h("div", msg ? { class: "error", title: msg } : {}, String(i));
      node.style.height = `${heights[i - 1]}px`;
      frag.append(node);
    }
    numbers.replaceChildren(frag);
  }
  function paint() {
    pending = 0;
    layer.replaceChildren(highlight(area.value, lenguaje));
    paintNumbers();
    // Two frames: the scrollbar already changed the usable width and wraps must be re-aligned.
    sync();
    requestAnimationFrame(() => {
      paintNumbers();
      sync();
    });
  }
  const schedule = () => { if (!pending) pending = requestAnimationFrame(paint); };
  function sync() {
    const top = area.scrollTop;
    layer.scrollTop = top;
    numbers.scrollTop = top;
    layer.scrollLeft = 0;
    area.scrollLeft = 0;
  }
  function position() {
    const before = area.value.slice(0, area.selectionStart);
    const linea = before.split("\n").length;
    return { linea, columna: area.selectionStart - before.lastIndexOf("\n"), lineas: area.value.split("\n").length };
  }
  area.addEventListener("input", () => { schedule(); alCambiar(area.value); alCursor(position()); });
  area.addEventListener("scroll", sync);
  for (const ev of ["keyup", "click", "select"]) area.addEventListener(ev, () => alCursor(position()));
  area.addEventListener("keydown", (e) => {
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); alGuardar(); return; }
    if (mod && (e.key.toLowerCase() === "f" || e.key.toLowerCase() === "h")) { e.preventDefault(); openFind(e.key.toLowerCase() === "h"); return; }
    if (e.key === "Escape") { escaped = true; closeFind(); return; }
    if (e.key === "Tab" && !escaped && !e.altKey && !mod) {
      // Tab indents (two spaces); Esc and then Tab leaves the editor (keyboard accessible).
      e.preventDefault();
      const { selectionStart: a, selectionEnd: b, value: v } = area;
      const start = v.lastIndexOf("\n", a - 1) + 1;
      if (a !== b && v.slice(a, b).includes("\n") || e.shiftKey) {
        const end = b;
        const block = v.slice(start, end);
        const nuevo = e.shiftKey ? block.replace(/^ {1,2}/gm, "") : block.replace(/^/gm, "  ");
        area.setRangeText(nuevo, start, end, "select");
      } else {
        area.setRangeText("  ", a, b, "end");
      }
      area.dispatchEvent(new Event("input"));
      return;
    }
    escaped = false;
    if (e.key === "Enter" && !mod && !e.shiftKey && !e.altKey) {
      // Keeps the indentation (and the Markdown list bullet).
      const { selectionStart: a, value: v } = area;
      const linea = v.slice(v.lastIndexOf("\n", a - 1) + 1, a);
      const indent = /^\s*/.exec(linea)[0];
      const bullet = lenguaje === "md" ? /^\s*([-*+]\s(?:\[[ xX]\]\s)?)/.exec(linea) : null;
      if (bullet && linea.trim() === bullet[1].trim()) return;   // empty bullet: plain Enter (ends the list)
      if (indent || bullet) {
        e.preventDefault();
        area.setRangeText(`\n${indent}${bullet ? bullet[1].replace(/\[[xX]\]/, "[ ]").trimStart() : ""}`, a, area.selectionEnd, "end");
        area.dispatchEvent(new Event("input"));
      }
    }
  });

  // Find and replace -----------------------------------------------------------------------------------------------
  const qFind = h("input", { type: "search", placeholder: t("fe.search"), "aria-label": t("ec.search_aria") });
  const qReplace = h("input", { type: "text", placeholder: t("ec.replace_placeholder"), "aria-label": t("ec.replace_placeholder") });
  const matchCase = h("input", { type: "checkbox", "aria-label": t("ec.case_aria") });
  const counter = h("span", { class: "tenue ec-contador", "aria-live": "polite" });
  const replaceRow = h("div", { class: "fila ec-fila-reemplazar", hidden: true });
  const mini = (text, action, title) => {
    const b = h("button", { type: "button", class: "boton pequeno fantasma", title: title || text, text });
    b.addEventListener("click", action);
    return b;
  };
  const bar = h("div", { class: "ec-buscar", hidden: true, role: "search" },
    h("div", { class: "fila" }, qFind, h("label", { class: "fila tenue", title: t("ec.case_aria") }, matchCase, "Aa"), counter,
      mini("\u2191", () => jump(-1), t("ec.prev")), mini("\u2193", () => jump(1), t("ec.next")),
      mini(t("ec.replace_dots"), () => { replaceRow.hidden = !replaceRow.hidden; if (!replaceRow.hidden) qReplace.focus(); }),
      mini("\u00D7", () => { closeFind(); area.focus(); }, t("ec.close_tip"))),
    replaceRow);
  replaceRow.append(qReplace, mini(t("ec.replace"), () => replaceOne(false)), mini(t("ec.replace_all"), () => replaceOne(true)));
  const normalize = (t) => (matchCase.checked ? t : t.toLowerCase());
  function matches() {
    const q = qFind.value;
    if (!q) return [];
    const text = normalize(area.value);
    const needle = normalize(q);
    const out = [];
    for (let i = text.indexOf(needle); i >= 0; i = text.indexOf(needle, i + Math.max(1, needle.length))) out.push(i);
    return out;
  }
  function report(current = -1) {
    const n = matches().length;
    counter.textContent = qFind.value ? (n ? `${current >= 0 ? `${current + 1} ` + t("ec.of") + " " : ""}${n}` : t("ec.count_none")) : "";
  }
  function select(start, end) {
    area.focus({ preventScroll: true });
    area.setSelectionRange(start, end);
    const linea = area.value.slice(0, start).split("\n").length;
    const row = numbers.children[linea - 1];
    if (row) {
      const top = row.offsetTop;
      area.scrollTop = Math.max(0, top - area.clientHeight / 2);
    }
    sync();
  }
  function jump(dir) {
    const list = matches();
    if (!list.length) return report();
    const from = dir > 0 ? area.selectionEnd : area.selectionStart - 1;
    let k = dir > 0 ? list.findIndex((i) => i >= from) : list.findLastIndex((i) => i <= from - 0);
    if (k < 0) k = dir > 0 ? 0 : list.length - 1;
    select(list[k], list[k] + qFind.value.length);
    report(k);
    qFind.focus();
  }
  function replaceOne(all) {
    const q = qFind.value;
    if (!q) return;
    if (all) {
      const list = matches();
      if (!list.length) return report();
      for (const i of [...list].reverse()) area.setRangeText(qReplace.value, i, i + q.length, "preserve");
      area.dispatchEvent(new Event("input"));
      counter.textContent = t("ec.replaced", { count: list.length });
      return;
    }
    const sel = area.value.slice(area.selectionStart, area.selectionEnd);
    if (normalize(sel) === normalize(q)) {
      area.setRangeText(qReplace.value, area.selectionStart, area.selectionEnd, "end");
      area.dispatchEvent(new Event("input"));
    }
    jump(1);
  }
  qFind.addEventListener("input", () => report());
  matchCase.addEventListener("change", () => report());
  qFind.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); jump(e.shiftKey ? -1 : 1); }
    if (e.key === "Escape") { e.preventDefault(); closeFind(); area.focus(); }
  });
  qReplace.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); replaceOne(false); }
    if (e.key === "Escape") { e.preventDefault(); closeFind(); area.focus(); }
  });
  function openFind(withReplace = false) {
    bar.hidden = false;
    replaceRow.hidden = !withReplace && replaceRow.hidden;
    const sel = area.value.slice(area.selectionStart, area.selectionEnd);
    if (sel && !sel.includes("\n")) qFind.value = sel;
    qFind.focus();
    qFind.select();
    report();
  }
  function closeFind() { bar.hidden = true; }

  const nodo = h("div", { class: "ec" }, bar, h("div", { class: "ec-cuerpo" }, numbers, textZone));
  let seenWidth = 0;
  const ro = typeof ResizeObserver === "function"
    ? new ResizeObserver(() => {
      const w = area.clientWidth;
      if (Math.abs(w - seenWidth) < 2) return;
      seenWidth = w;
      paintedLines = -1;
      schedule();
    })
    : null;
  ro?.observe(textZone);

  return {
    nodo,
    area,
    fijar(texto, lang = lenguaje) {
      lenguaje = lang;
      nodo.dataset.lenguaje = lang;
      area.value = texto ?? "";
      area.scrollTop = 0;
      area.scrollLeft = 0;
      paintedLines = -1;
      paint();
    },
    repintar: paint,
    valor: () => area.value,
    lenguaje: () => lenguaje,
    irALinea(n, columna = 1) {
      const lineas = area.value.split("\n");
      const k = Math.min(Math.max(1, n), lineas.length);
      const start = lineas.slice(0, k - 1).reduce((s, l) => s + l.length + 1, 0) + Math.max(0, columna - 1);
      select(start, start + Math.max(0, (lineas[k - 1] || "").length - Math.max(0, columna - 1)));
    },
    marcar(mapa) { marcas = new Map(Object.entries(mapa || {}).map(([k, v]) => [Number(k), v])); paintedLines = -1; paintNumbers(); },
    buscar: openFind,
    enfocar: () => area.focus(),
    estado: () => ({ seleccion: [area.selectionStart, area.selectionEnd], scroll: [area.scrollTop, area.scrollLeft] }),
    restaurar(e) {
      if (!e) return;
      area.setSelectionRange(...e.seleccion);
      [area.scrollTop, area.scrollLeft] = e.scroll;
      sync();
    },
    posicion: position,
  };
}

export function codeDiffView(lineas) {
  let a = 0;
  let b = 0;
  return h("div", { class: "ec-diff", role: "table", "aria-label": t("ec.diff_aria") },
    lineas.map((l) => {
      if (l.tipo !== "nueva") a++;
      if (l.tipo !== "quitada") b++;
      return h("div", { class: `ec-diff-fila dif-${l.tipo}`, role: "row" },
        h("span", { class: "ec-diff-n", text: l.tipo === "nueva" ? "" : String(a) }),
        h("span", { class: "ec-diff-n", text: l.tipo === "quitada" ? "" : String(b) }),
        h("span", { class: "ec-diff-signo", text: l.tipo === "nueva" ? "+" : l.tipo === "quitada" ? "\u2212" : " " }),
        h("span", { class: "ec-diff-texto", text: l.texto || " " }));
    }));
}

export function splitter(contenedor, variable, clave, { minimo = 140, maximo = 640, inicial = 240, invertir = false } = {}) {
  const handle = h("div", { class: "ec-divisor", role: "separator", tabindex: "0", "aria-orientation": "vertical", title: t("ec.drag_tip") }, icon("asa"));
  let ancho = inicial;
  try { ancho = Number(localStorage.getItem(clave)) || inicial; } catch { /* */ }
  const apply = (px) => {
    ancho = Math.round(Math.min(maximo, Math.max(minimo, px)));
    contenedor.style.setProperty(variable, `${ancho}px`);
    handle.setAttribute("aria-valuenow", String(ancho));
    try { localStorage.setItem(clave, String(ancho)); } catch { /* */ }
  };
  apply(ancho);
  handle.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    handle.setPointerCapture(e.pointerId);
    const x0 = e.clientX;
    const w0 = ancho;
    const move = (ev) => apply(w0 + (invertir ? x0 - ev.clientX : ev.clientX - x0));
    const up = () => { handle.removeEventListener("pointermove", move); handle.removeEventListener("pointerup", up); };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", up);
  });
  handle.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { e.preventDefault(); apply(ancho + (invertir ? 20 : -20)); }
    if (e.key === "ArrowRight") { e.preventDefault(); apply(ancho + (invertir ? -20 : 20)); }
  });
  return handle;
}
