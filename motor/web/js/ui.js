// UI pieces: build elements without HTML injection, notices, dialogs, loading and empty states, icons.
import { t } from "./i18n/index.js";

// Props accept canonical English keys and the legacy Spanish ones (`text`/`texto`, `class`/`clase`)
// until the remaining views migrate.
export function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2), value);
    else if (key === "class" || key === "clase") el.className = value;
    else if (key === "text" || key === "texto") el.textContent = value;
    else if (key === "style") el.style.cssText = value;   // CSSOM: CSP allows it, a style attribute does not
    else if (key in el && typeof value !== "string") el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  append(el, children);
  return el;
}

function append(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

export function clear(el, ...children) { el.replaceChildren(); append(el, children); return el; }

// Icon vocabulary keys are shared with the HTML (`data-icono`) and CSS (`.icono-<name>`); they stay
// as they are until the final phase renames them together with the class map.
const ICON_PATHS = {
  inicio: "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  proyectos: "M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  flujos: "M5 5h5v5H5zM14 14h5v5h-5zM7.5 10v4a2 2 0 0 0 2 2H14M14 7.5h3a2 2 0 0 1 2 2V14",
  catalogo: "M4 5h7v6H4zM13 5h7v6h-7zM4 13h7v6H4zM13 13h7v6h-7z",
  herramienta: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19 12l2-1-1-3-2 .3-1.4-1.4.3-2-3-1-1 2h-2l-1-2-3 1 .3 2L5.7 7.3 3.7 7l-1 3 2 1v2l-2 1 1 3 2-.3 1.4 1.4-.3 2 3 1 1-2h2l1 2 3-1-.3-2 1.4-1.4 2 .3 1-3-2-1z",
  mas: "M12 5v14M5 12h14",
  carpeta: "M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  buscar: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM21 21l-5-5",
  flecha: "M5 12h14M13 6l6 6-6 6",
  descargar: "M12 4v12M6 10l6 6 6-6M4 20h16",
  subir: "M12 20V8M6 14l6-6 6 6M4 4h16",
  check: "M5 12l5 5 9-10",
  deshacer: "M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3",
  arriba: "M12 19V5M5 12l7-7 7 7",
  siguiente: "M9 6l6 6-6 6",
  editar: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  creador: "M12 3l2.5 5.5L20 9l-4 4 1 6-5-3-5 3 1-6-4-4 5.5-.5z",
  chat: "M4 5h16v11H9l-5 4z",
  conexiones: "M9 7a3 3 0 1 0 0 .01M15 17a3 3 0 1 0 0 .01M10.5 9.5l3 5M7 12H4M20 12h-3",
  mcp: "M4 8h4v8H4zM16 8h4v8h-4zM8 11h8M8 13h8M10 4v4M14 4v4M10 16v4M14 16v4",
  conectar: "M12 5v14M5 12h14M8 8l8 8M16 8l-8 8",
  puntos: "M5 12h.01M12 12h.01M19 12h.01",
  abajo: "M6 9l6 6 6-6",
  etiqueta: "M3 12V4h8l10 10-8 8zM7.5 7.5h.01",
  lista: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
  rejilla: "M4 5h7v6H4zM13 5h7v6h-7zM4 13h7v6H4zM13 13h7v6h-7z",
  asa: "M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01",
  copiar: "M8 8h12v12H8zM4 16V4h12",
  basura: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13",
  subirArchivo: "M12 15V4M7 9l5-5 5 5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4",
  zip: "M6 3h9l4 4v13a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zM11 4v2M11 8v2M11 12v2M10 16h2v2h-2z",
  cerrar: "M6 6l12 12M18 6L6 18",
  // Chevron pointing left: collapse the sidebar (it rotates 180 degrees when expanded).
  plegar: "M15 6l-6 6 6 6",
};

export function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  // Own size (1.5.26): without it, an SVG with no CSS rule stretches to its box width (200 px icons).
  svg.setAttribute("width", "18");
  svg.setAttribute("height", "18");
  svg.setAttribute("class", `icono icono-${name}`);
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", ICON_PATHS[name] || "");
  svg.append(p);
  return svg;
}

// Option objects accept English keys and their legacy Spanish ones (see `opt` helpers below).
export function button(text, action, opts = {}) {
  const cls = opt(opts, "class", "clase", "");
  const iconName = opts.icon ?? opts.icono;
  const title = opts.title ?? opts.titulo;
  const b = h("button", { type: "button", class: `boton ${cls}`.trim(), title }, iconName ? icon(iconName) : null, text);
  b.addEventListener("click", () => busy(b, action));
  return b;
}

/** Legacy Spanish key `es` for canonical key `en`; falls back to `fallback` when neither is present. */
function opt(opts, en, es, fallback = undefined) {
  if (opts[en] !== undefined) return opts[en];
  if (opts[es] !== undefined) return opts[es];
  return fallback;
}

export async function busy(b, action) {
  if (!action || b.disabled) return;
  const before = [...b.childNodes];
  b.disabled = true;
  b.replaceChildren(h("span", { class: "giro", "aria-hidden": "true" }), ` ${t("ui.busy")}`);
  try {
    await action();
  } catch (e) {
    notify(e.message || String(e), "mal");
  } finally {
    if (b.isConnected) { b.disabled = false; b.replaceChildren(...before); }
  }
}

export function notify(text, kind = "") {
  const a = h("div", { class: `aviso ${kind}`, text });
  document.getElementById("avisos").append(a);
  setTimeout(() => a.remove(), kind === "mal" ? 8000 : 4500);
}

// Notice with one button (e.g. "Undo"): lasts longer than a normal one and is removed when pressed.
export function notifyWithAction(text, buttonText, action, { seconds = 10 } = {}) {
  const b = h("button", { type: "button", class: "aviso-accion" }, buttonText);
  const a = h("div", { class: "aviso con-accion" }, h("span", { text }), b);
  b.addEventListener("click", async () => {
    b.disabled = true;
    try { await action(); a.remove(); } catch (e) { b.disabled = false; notify(e.message || String(e), "mal"); }
  });
  document.getElementById("avisos").append(a);
  setTimeout(() => a.remove(), seconds * 1000);
  return a;
}

export const badge = (text, kind = "") => h("span", { class: `insignia ${kind}`, text });
export const loading = (text = t("common.loading")) => h("div", { class: "cargando" }, h("span", { class: "giro" }), text);
export const empty = (title, text, ...actions) => h("div", { class: "vacio" },
  h("span", { class: "vacio-icono", "aria-hidden": "true" }, icon("carpeta")),
  h("h3", { text: title }), h("p", { text }), h("div", { class: "fila vacio-acciones" }, actions));

// Page title and description are redundant with the sidebar menu: only the actions are rendered (if any).
export function header(_title, _description, ...actions) {
  const buttons = actions.filter(Boolean);
  if (!buttons.length) return null;
  return h("div", { class: "cabecera cabecera-acciones" }, h("div", { class: "fila" }, buttons));
}

// Generic dialog. `actions`: [{ text, class, action }] (Spanish keys accepted); if `action` returns
// anything other than false, it closes and the promise resolves with that value. Closing or
// cancelling resolves with null; passing `cancel: null` hides the cancel button.
export function dialog(opts = {}) {
  const title = opt(opts, "title", "titulo");
  const content = opt(opts, "content", "contenido");
  const actions = opt(opts, "actions", "acciones", []);
  const cancel = ("cancel" in opts || "cancelar" in opts) ? (opts.cancel ?? opts.cancelar) : t("common.cancel");
  const d = document.getElementById("dialogo");
  return new Promise((resolve) => {
    const finish = (value) => { d.close(); resolve(value); };
    const buttons = actions.map((a) => {
      const b = h("button", { type: "button", class: `boton ${opt(a, "class", "clase", "")}` }, opt(a, "text", "texto"));
      b.addEventListener("click", () => busy(b, async () => {
        const run = opt(a, "action", "accion");
        const r = run ? await run() : true;
        if (r !== false) finish(r === undefined ? true : r);
      }));
      return b;
    });
    clear(d, h("div", { class: "dialogo-cuerpo" }, h("h2", { text: title }), content),
      h("div", { class: "dialogo-pie" }, cancel ? h("button", { type: "button", class: "boton fantasma", onclick: () => finish(null) }, cancel) : null, buttons));
    d.onclose = () => { if (!d.open) resolve(null); };   // a late "close" of the previous dialog arrives while this one is open
    d.showModal();
    (d.querySelector("input:not([hidden]), select, textarea") || buttons[buttons.length - 1])?.focus();
  });
}

export async function confirm(opts = {}) {
  const title = opt(opts, "title", "titulo");
  const text = opt(opts, "text", "texto");
  const yes = opt(opts, "yes", "si", t("ui.confirm.yes"));
  const danger = opt(opts, "danger", "peligro", false);
  const checkbox = opt(opts, "checkbox", "casilla");
  const mark = checkbox ? h("input", { type: "checkbox" }) : null;
  const content = h("div", { class: "pila" }, h("p", { text }), checkbox ? h("label", { class: "casilla" }, mark, h("span", { text: checkbox })) : null);
  const r = await dialog({ title, content, actions: [{ text: yes, class: danger ? "peligro lleno" : "primario", action: () => ({ checkbox: !!mark?.checked, casilla: !!mark?.checked }) }] });
  return r || null;
}

export async function askFor(opts = {}) {
  const title = opt(opts, "title", "titulo");
  const description = opt(opts, "description", "explicacion");
  const fields = opt(opts, "fields", "campos");
  const yes = opt(opts, "yes", "si", t("common.save"));
  const inputs = fields.map((f) => h("input", { type: "text", value: opt(f, "value", "valor") || "",
    placeholder: opt(f, "placeholder", "ayuda") || "", "aria-label": opt(f, "label", "etiqueta") }));
  const content = h("div", { class: "pila" }, description ? h("p", { class: "tenue", text: description }) : null,
    fields.map((f, i) => h("label", { class: "campo" }, opt(f, "label", "etiqueta"), inputs[i])));
  return dialog({ title, content, actions: [{ text: yes, class: "primario", action: () => {
    const values = Object.fromEntries(fields.map((f, i) => [opt(f, "name", "nombre"), inputs[i].value.trim()]));
    const missing = fields.find((f) => opt(f, "required", "obligatorio") && !values[opt(f, "name", "nombre")]);
    if (missing) { notify(t("ui.prompt.missing", { label: opt(missing, "label", "etiqueta") }), "mal"); return false; }
    return values;
  } }] });
}

export function pickMany(options, checked = []) {
  const boxes = options.map((o) => h("input", { type: "checkbox", value: opt(o, "value", "valor"), checked: checked.includes(opt(o, "value", "valor")) }));
  const list = h("ul", { class: "lista desplazable" }, options.map((o, i) => h("li", {},
    h("label", { class: "casilla", style: "flex:1" }, boxes[i], h("span", {}, h("b", { text: opt(o, "title", "titulo") }),
      opt(o, "detail", "detalle") ? h("div", { class: "tenue", text: opt(o, "detail", "detalle") }) : null)))));
  const values = () => boxes.filter((b) => b.checked).map((b) => b.value);
  // `nodo`/`valores` are the legacy Spanish keys still read by the views.
  return { node: list, values, nodo: list, valores: values };
}

export function downloadJSON(name, data) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = h("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function tabs(names, onChange, initial) {
  const bar = h("div", { class: "pestanas", role: "tablist" });
  const buttons = names.map(([id, text]) => h("button", { type: "button", role: "tab", "aria-selected": String(id === initial), onclick: () => select(id) }, text));
  function select(id) {
    buttons.forEach((b, i) => b.setAttribute("aria-selected", String(names[i][0] === id)));
    onChange(id);
  }
  bar.append(...buttons);
  return bar;
}

// Dropdown menu next to a button. `options`: [{ text, icon, action, danger }] or "-" to separate.
// Closes when picking, with Escape, when clicking outside or when scrolling the page; arrows walk the options.
let openMenu = null;
export function menu(anchor, options) {
  const previous = openMenu;
  closeMenu();
  if (previous?.anchor === anchor) return;
  const box = h("div", { class: "menu-flotante", role: "menu" });
  for (const o of options.filter(Boolean)) {
    if (o === "-") { box.append(h("hr", {})); continue; }
    box.append(h("button", { type: "button", role: "menuitem", class: opt(o, "danger", "peligro") ? "peligro" : null,
      onclick: () => { closeMenu(true); (opt(o, "action", "accion"))(); } }, opt(o, "icon", "icono") ? icon(opt(o, "icon", "icono")) : null, opt(o, "text", "texto")));
  }
  document.body.append(box);
  const r = anchor.getBoundingClientRect();
  const width = box.offsetWidth, height = box.offsetHeight;
  box.style.left = `${Math.max(8, Math.min(r.right - width, window.innerWidth - width - 8))}px`;
  box.style.top = `${r.bottom + 4 + height > window.innerHeight ? Math.max(8, r.top - height - 4) : r.bottom + 4}px`;
  const outside = (e) => { if (!box.contains(e.target) && !anchor.contains(e.target)) closeMenu(); };
  const key = (e) => {
    const buttons = [...box.querySelectorAll("button")];
    const i = buttons.indexOf(document.activeElement);
    if (e.key === "Escape") { e.preventDefault(); closeMenu(true); }
    else if (e.key === "ArrowDown") { e.preventDefault(); buttons[(i + 1) % buttons.length]?.focus(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); buttons[(i - 1 + buttons.length) % buttons.length]?.focus(); }
    else if (e.key === "Tab") closeMenu();
  };
  const onScroll = () => closeMenu();
  document.addEventListener("pointerdown", outside, true);
  document.addEventListener("keydown", key, true);
  window.addEventListener("scroll", onScroll, { capture: true, once: true });
  openMenu = { box, anchor, remove: () => {
    document.removeEventListener("pointerdown", outside, true);
    document.removeEventListener("keydown", key, true);
    window.removeEventListener("scroll", onScroll, { capture: true });
  } };
  anchor.setAttribute("aria-expanded", "true");
  box.querySelector("button")?.focus();
}

export function closeMenu(refocus = false) {
  if (!openMenu) return;
  const { box, anchor, remove } = openMenu;
  openMenu = null;
  remove();
  box.remove();
  anchor.setAttribute("aria-expanded", "false");
  if (refocus && anchor.isConnected) anchor.focus();
}

// Spanish aliases (1.x compatibility): kept until the remaining views migrate (lots 2..15).
export {
  clear as vaciar, icon as icono, button as boton, busy as ocupado, notify as avisar,
  notifyWithAction as avisarConAccion, badge as insignia, loading as cargando, empty as vacio,
  header as cabecera, dialog as dialogo, confirm as confirmar, askFor as pedirDatos,
  pickMany as elegirVarios, downloadJSON as descargarJSON, tabs as pestanas, closeMenu as cerrarMenu,
};
