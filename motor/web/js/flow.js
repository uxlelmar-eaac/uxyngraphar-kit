// Assistant flow: a diagram to see it, one sentence explaining it and an editor to change it without
// typing ids or JSON.

import { h, clear } from "./ui.js";
import { t } from "./i18n/index.js";

// Flow-specific icons (same stroke as the ui.js ones). Icon keys are shared with the views that call
// `flowIcon("pedido")` and with `MODOS.*.icono`; they stay until the final class-map phase.
const ICON_PATHS = {
  pedido: "M4 5h16v11H9l-5 4z",
  mano: "M8 11V5a1.5 1.5 0 0 1 3 0v5M11 10V4a1.5 1.5 0 0 1 3 0v6M14 10V5.5a1.5 1.5 0 0 1 3 0V14a6 6 0 0 1-6 6h-1a6 6 0 0 1-5-2.7L3 14.5a1.5 1.5 0 0 1 2.4-1.8L8 15",
  ojo: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  ancla: "M12 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM12 8v13M5 13a7 7 0 0 0 14 0M8 12H5M19 12h-3",
  pasos: "M4 6h3v3H4zM4 15h3v3H4zM10 7.5h10M10 16.5h10M5.5 9v6",
  resultado: "M5 12l5 5 9-10",
  sistema: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5",
  flecha: "M5 12h14M13 6l6 6-6 6",
  mas: "M12 5v14M5 12h14",
  quitar: "M6 6l12 12M18 6L6 18",
};

export function flowIcon(name, cls = "") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "2",
    "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" })) svg.setAttribute(k, v);
  if (cls) svg.setAttribute("class", cls);
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", ICON_PATHS[name] || "");
  svg.append(p);
  return svg;
}

// The flow `modo` values and `titulo`/`texto`/`ejemplo` member keys are read by other views (My
// projects, Flows) and stored in saved flows, so they keep their names; the texts resolve through t()
// on every read (getters) so a language switch repaints without reloading.
export const MODES = {
  manual: { get titulo() { return t("flow.mode.manual.title"); }, get texto() { return t("flow.mode.manual.text"); },
    icono: "mano", tono: "neutro", get ejemplo() { return t("flow.mode.manual.example"); } },
  leer_por_defecto: { get titulo() { return t("flow.mode.read_default.title"); }, get texto() { return t("flow.mode.read_default.text"); },
    icono: "ojo", tono: "bien", get ejemplo() { return t("flow.mode.read_default.example"); } },
  trabajar_con: { get titulo() { return t("flow.mode.work_with.title"); }, get texto() { return t("flow.mode.work_with.text"); },
    icono: "ancla", tono: "acento", get ejemplo() { return t("flow.mode.work_with.example"); } },
  secuencia: { get titulo() { return t("flow.mode.secuencia.title"); }, get texto() { return t("flow.mode.secuencia.text"); },
    icono: "pasos", tono: "aviso", get ejemplo() { return t("flow.mode.secuencia.example"); } },
};

// Empty flow shape: contract of the saved flow JSON (`formato`, `modo`, `leer_por_defecto`,
// `trabajar_con`, `secuencia`, `conflictos`, `preset`); keys and values stay.
export const EMPTY_FLOW = { formato: 1, modo: "manual", leer_por_defecto: [], trabajar_con: null, secuencia: [], conflictos: "preguntar", preset: null };

const systemTitle = (systems, id) => (systems.find((p) => p.id === id) || {}).titulo || id;
const joinList = (xs) => xs.length <= 1 ? (xs[0] || "") : `${xs.slice(0, -1).join(", ")} ${t("flow.list_and")} ${xs[xs.length - 1]}`;

// One plain-language sentence with what the assistant will do.
export function summary(flow, systems) {
  const f = { ...EMPTY_FLOW, ...(flow || {}) };
  const names = (ids) => ids.map((id) => `\u00AB${systemTitle(systems, id)}\u00BB`);
  if (f.modo === "leer_por_defecto") return f.leer_por_defecto.length
    ? t("flow.summary.read_default", { list: joinList(names(f.leer_por_defecto)) })
    : t("flow.summary.read_default_empty");
  if (f.modo === "trabajar_con") return f.trabajar_con
    ? t("flow.summary.work_with", { name: names([f.trabajar_con])[0] })
    : t("flow.summary.work_with_empty");
  if (f.modo === "secuencia") return f.secuencia.length
    ? t("flow.summary.sequence", { steps: f.secuencia.length === 1 ? t("flow.steps_one") : t("flow.steps_many", { count: f.secuencia.length }), list: names(f.secuencia).join(" \u2192 ") })
    : t("flow.summary.sequence_empty");
  return t("flow.summary.manual");
}

const node = (text, { cls = "", detail = "", icon = "", number = null } = {}) => h("div", { class: `nodo ${cls}`.trim() },
  number !== null ? h("span", { class: "nodo-numero", text: String(number) }) : icon ? flowIcon(icon, "nodo-icono") : null,
  h("span", { class: "nodo-texto" }, text, detail ? h("small", { text: detail }) : null));
const arrow = () => h("span", { class: "flecha" }, flowIcon("flecha"));

export function diagram(flow, systems, opts = {}) {
  const compact = opts.compact ?? opts.compacto ?? false;   // `compacto`: legacy Spanish key from the views
  const f = { ...EMPTY_FLOW, ...(flow || {}) };
  const parts = [node(t("flow.diagram.you"), { cls: "extremo", icon: "pedido" })];
  if (f.modo === "manual") parts.push(arrow(), node(t("flow.diagram.ask"), { detail: t("flow.diagram.ask_detail"), icon: "mano" }));
  if (f.modo === "leer_por_defecto") parts.push(arrow(), node(t("flow.diagram.keep", { count: f.leer_por_defecto.length }),
    { icon: "ojo", detail: f.leer_por_defecto.map((id) => systemTitle(systems, id)).join(", ") || t("flow.diagram.keep_none") }), arrow(), node(t("flow.diagram.apply_named"), { icon: "mano" }));
  if (f.modo === "trabajar_con") parts.push(arrow(), node(f.trabajar_con ? systemTitle(systems, f.trabajar_con) : t("flow.diagram.none_picked"),
    { cls: "base", icon: "ancla", detail: t("flow.diagram.base_always") }), arrow(), node(t("flow.diagram.plus_named"), { icon: "mano" }));
  if (f.modo === "secuencia") {
    if (!f.secuencia.length) parts.push(arrow(), node(t("flow.diagram.no_steps"), { icon: "pasos" }));
    f.secuencia.forEach((id, i) => parts.push(arrow(), node(systemTitle(systems, id), { cls: i === 0 ? "base" : "", number: i + 1 })));
  }
  parts.push(arrow(), node(t("flow.diagram.result"), { cls: "extremo final", icon: "resultado" }));
  return h("div", { class: `diagrama tono-${MODES[f.modo]?.tono || "neutro"}${compact ? " compacto" : ""}`, role: "img",
    "aria-label": t("flow.diagram.aria", { mode: MODES[f.modo]?.titulo || f.modo, summary: summary(f, systems) }) }, parts);
}

// Card for one system, toggled with a click.
function card(p, checked, onToggle, { kind = "checkbox" } = {}) {
  return h("button", { type: "button", class: "ficha-sistema", role: kind, "aria-checked": String(checked), onclick: onToggle },
    h("span", { class: "ficha-marca", "aria-hidden": "true" }, checked ? flowIcon("resultado") : null),
    h("span", { class: "ficha-texto" }, h("b", { text: p.titulo }), p.descripcion ? h("small", { text: p.descripcion }) : null));
}

// Editor. `systems`: [{id, titulo, descripcion}] the flow can use. Returns { node, value() }.
export function flowEditor(initialFlow, systems, onChange = () => {}) {
  const f = { ...EMPTY_FLOW, ...(initialFlow || {}) };
  f.leer_por_defecto = [...f.leer_por_defecto];
  f.secuencia = [...f.secuencia];
  const root = h("div", { class: "pila editor-flujo" });
  const groupName = "modo-" + Math.random().toString(36).slice(2);

  function value() {
    return { formato: 1, conflictos: "preguntar", modo: f.modo,
      leer_por_defecto: f.modo === "leer_por_defecto" ? f.leer_por_defecto : [],
      trabajar_con: f.modo === "trabajar_con" ? f.trabajar_con : null,
      secuencia: f.modo === "secuencia" ? f.secuencia : [] };
  }

  function changed() { render(); onChange(value()); }

  function modeSelector() {
    return h("div", { class: "modos", role: "radiogroup", "aria-label": t("flow.editor.mode_aria") },
      Object.entries(MODES).map(([id, m]) => h("label", { class: `modo tono-${m.tono}` },
        h("input", { type: "radio", name: groupName, value: id, checked: f.modo === id, onchange: () => { f.modo = id; changed(); } }),
        h("span", { class: "modo-icono" }, flowIcon(m.icono)),
        h("b", { text: m.titulo }), h("div", { class: "tenue", text: m.texto }),
        m.ejemplo ? h("div", { class: "modo-ejemplo", text: m.ejemplo }) : null)));
  }

  function detail() {
    if (!systems.length && f.modo !== "manual") return h("p", { class: "banda aviso", text: t("flow.editor.needs_systems") });
    if (f.modo === "leer_por_defecto") {
      return h("div", { class: "pila" }, h("h3", { text: t("flow.editor.keep_title") }),
        h("div", { class: "fichas" }, systems.map((p) => card(p, f.leer_por_defecto.includes(p.id), () => {
          f.leer_por_defecto = f.leer_por_defecto.includes(p.id) ? f.leer_por_defecto.filter((x) => x !== p.id) : [...f.leer_por_defecto, p.id];
          changed();
        }))));
    }
    if (f.modo === "trabajar_con") {
      return h("div", { class: "pila" }, h("h3", { text: t("flow.editor.base_title") }),
        h("div", { class: "fichas", role: "radiogroup", "aria-label": t("flow.editor.base_aria") }, systems.map((p) => card(p, f.trabajar_con === p.id, () => {
          f.trabajar_con = f.trabajar_con === p.id ? null : p.id;
          changed();
        }, { kind: "radio" }))));
    }
    if (f.modo === "secuencia") return stepsEditor();
    return h("p", { class: "tenue", text: t("flow.editor.manual_hint") });
  }

  function stepsEditor() {
    const list = h("ol", { class: "pasos" });
    let dragged = null;
    f.secuencia.forEach((id, i) => {
      const move = (d) => { const j = i + d; [f.secuencia[i], f.secuencia[j]] = [f.secuencia[j], f.secuencia[i]]; changed(); };
      const li = h("li", { draggable: true },
        h("span", { class: "asa", title: t("flow.editor.drag_hint"), "aria-hidden": "true", text: "\u2807" }),
        h("span", { class: "numero", text: String(i + 1) }), h("span", { class: "espacio", text: systemTitle(systems, id) }),
        h("button", { type: "button", class: "boton pequeno fantasma", disabled: i === 0, "aria-label": t("flow.editor.move_up_aria"), title: t("flow.editor.move_up_title"), onclick: () => move(-1) }, "\u2191"),
        h("button", { type: "button", class: "boton pequeno fantasma", disabled: i === f.secuencia.length - 1, "aria-label": t("flow.editor.move_down_aria"), title: t("flow.editor.move_down_title"), onclick: () => move(1) }, "\u2193"),
        h("button", { type: "button", class: "boton pequeno fantasma", "aria-label": t("flow.editor.remove_aria"), title: t("flow.editor.remove_title"), onclick: () => { f.secuencia.splice(i, 1); changed(); } }, flowIcon("quitar")));
      li.addEventListener("dragstart", () => { dragged = i; li.classList.add("arrastrando"); });
      li.addEventListener("dragend", () => li.classList.remove("arrastrando"));
      li.addEventListener("dragover", (e) => e.preventDefault());
      li.addEventListener("drop", (e) => {
        e.preventDefault();
        if (dragged === null || dragged === i) return;
        const [moved] = f.secuencia.splice(dragged, 1);
        f.secuencia.splice(i, 0, moved);
        changed();
      });
      list.append(li);
    });
    const available = systems.filter((p) => !f.secuencia.includes(p.id));
    return h("div", { class: "pila" }, h("h3", { text: t("flow.editor.steps_title") }),
      f.secuencia.length ? list : h("p", { class: "tenue", text: t("flow.editor.steps_empty") }),
      available.length ? h("div", { class: "pila" }, h("div", { class: "tenue", text: t("flow.editor.add_next") }),
        h("div", { class: "fila" }, available.map((p) => h("button", { type: "button", class: "chip-anadir", onclick: () => { f.secuencia.push(p.id); changed(); } },
          flowIcon("mas"), p.titulo)))) : null);
  }

  function render() {
    clear(root, h("h3", { text: t("flow.editor.preview_title") }), diagram(value(), systems),
      h("p", { class: "resumen-flujo", text: summary(value(), systems) }),
      h("h3", { text: t("flow.editor.pick_mode"), style: "margin-top:8px" }), modeSelector(), detail());
  }

  render();
  // `nodo`/`valor` are the legacy Spanish keys still read by the views.
  return { node: root, value, nodo: root, valor: value };
}

// Spanish aliases (1.x compatibility): kept until the remaining views migrate (lots 2..15).
export { flowIcon as iconoFlujo, MODES as MODOS, EMPTY_FLOW as FLUJO_VACIO, summary as resumen, diagram as diagrama, flowEditor as editorFlujo };
