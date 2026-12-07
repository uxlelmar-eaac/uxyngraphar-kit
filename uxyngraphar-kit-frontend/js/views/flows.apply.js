// Dialogs to apply a flow to projects and create one from a project.

import { get, post, baseName } from "../api.js";
import { h, clear, button, badge, notify, dialog } from "../ui.js";
import { diagram, MODOS } from "../flow.js";
import { sistemasTexto as systemsText, proyectosTexto as projectsText } from "./flows.preferences.js";
import { t } from "../i18n/index.js";

// `aplicar`: legacy Spanish name still used inside the flows family context.
export async function aplicar(g, titulos) {
  const list = (await get("/api/projects")).filter((p) => p.existe);
  if (!list.length) return notify(t("flows.apply.no_projects"), "mal");
  const marked = new Set();
  const newMode = MODOS[g.flujo?.modo]?.titulo || g.flujo?.modo;
  const filter = h("input", { type: "search", placeholder: t("flows.apply.search"), "aria-label": t("projects.search_aria") });
  const rows = h("ul", { class: "lista desplazable lista-aplicar" });
  const selectionSummary = h("div", { class: "banda acento resumen-aplicar", role: "status" });
  const missing = (p) => g.sistemas.filter((id) => !(p.sistemas || []).includes(id));

  const renderSummary = () => {
    const chosen = list.filter((p) => marked.has(p.ruta));
    const install = chosen.reduce((n, p) => n + missing(p).length, 0);
    selectionSummary.textContent = chosen.length
      ? t("flows.apply.marked", { count: projectsText(chosen.length), systems: install, mode: newMode })
      : t("flows.apply.pick_hint");
  };
  const render = () => {
    const q = filter.value.trim().toLowerCase();
    clear(rows, list.filter((p) => !q || `${p.nombre} ${p.grupo}`.toLowerCase().includes(q)).map((p) => {
      const fresh = missing(p);
      const changesMode = p.modo !== (g.flujo?.modo || "manual");
      return h("li", {}, h("label", { class: "casilla", style: "flex:1" },
        h("input", { type: "checkbox", checked: marked.has(p.ruta), onchange: (e) => { e.target.checked ? marked.add(p.ruta) : marked.delete(p.ruta); renderSummary(); } }),
        h("span", { class: "espacio" }, h("b", { text: p.nombre }), h("div", { class: "tenue", text: `${p.grupo} \u00B7 ${systemsText((p.sistemas || []).length)} \u00B7 ${t("flows.apply.now", { mode: MODOS[p.modo]?.titulo || t("flows.apply.no_flow") })}` }))),
        h("span", { class: "fila", style: "gap:6px;justify-content:flex-end" },
          fresh.length ? badge(t("flows.apply.to_install", { count: fresh.length }), "aviso") : badge(t("flows.apply.has_all"), "bien"),
          changesMode ? badge(t("flows.apply.changes_shape"), "acento") : null));
    }));
  };
  const markAll = (yes) => { list.forEach((p) => yes ? marked.add(p.ruta) : marked.delete(p.ruta)); render(); renderSummary(); };
  filter.addEventListener("input", render);
  render();
  renderSummary();

  const repos = await dialog({ title: t("flows.apply.title", { name: g.nombre }), content: h("div", { class: "pila" },
    diagram(g.flujo, titulos),
    h("p", { class: "tenue", text: t("flows.apply.text") }),
    h("div", { class: "fila" }, h("div", { class: "espacio" }, filter),
      h("button", { type: "button", class: "boton pequeno", onclick: () => markAll(true) }, t("flows.apply.mark_all")),
      h("button", { type: "button", class: "boton pequeno fantasma", onclick: () => markAll(false) }, t("flows.apply.none"))),
    rows, selectionSummary),
    actions: [{ text: t("flows.apply.confirm"), class: "primario", action: () => marked.size ? [...marked] : (notify(t("flows.apply.pick_one"), "mal"), false) }] });
  if (!repos) return;
  const results = await post("/api/flows/apply", { id: g.id, repos });
  const failures = results.filter((r) => r.error);
  await dialog({ title: failures.length ? t("flows.apply.applied_problems") : t("flows.apply.applied"), cancel: t("common.close"),
    content: h("div", { class: "pila" },
      h("div", { class: `banda ${failures.length ? "aviso" : "bien"}`, text: failures.length
        ? t("flows.apply.partial", { done: results.length - failures.length, total: results.length })
        : t("flows.apply.done_count", { count: projectsText(results.length) }) }),
      h("ul", { class: "lista" }, results.map((r) => h("li", {}, h("b", { class: "espacio", text: baseName(r.ruta) }),
        r.error ? h("span", { class: "insignia mal", text: r.error }) : badge(r.instalados.length ? t("flows.apply.installed_count", { count: systemsText(r.instalados.length) }) : t("flows.apply.ready"), "bien"))))) });
}

// Create a flow copying the systems and way of working of a project.
export async function desdeProyecto() {
  const list = (await get("/api/projects")).filter((p) => p.existe && (p.sistemas || []).length);
  if (!list.length) { notify(t("flows.from.no_systems"), "mal"); return null; }
  let picked = null;
  const name = h("input", { type: "text", placeholder: t("flows.from.name_placeholder"), "aria-label": t("flows.from.name_aria") });
  const description = h("input", { type: "text", "aria-label": t("flows.from.desc_aria") });
  const group = "origen-" + Math.random().toString(36).slice(2);
  const options = h("div", { class: "fichas", role: "radiogroup", "aria-label": t("flows.from.origin_aria") }, list.map((p) => h("label", { class: "ficha-sistema ficha-radio" },
    h("input", { type: "radio", name: group, onchange: () => { picked = p; if (!name.value.trim()) name.value = t("flows.from.like", { name: p.nombre }); } }),
    h("span", { class: "ficha-texto" }, h("b", { text: p.nombre }),
      h("small", { text: `${systemsText(p.sistemas.length)} \u00B7 ${MODOS[p.modo]?.titulo || t("flows.from.no_own_flow")}` })))));
  return dialog({ title: t("flows.from.title"), content: h("div", { class: "pila" },
    h("p", { class: "tenue", text: t("flows.from.text") }),
    options,
    h("label", { class: "campo" }, t("flow_tab.name"), name),
    h("label", { class: "campo" }, t("flow_tab.description"), description)),
  actions: [{ text: t("flows.from.create"), class: "primario", action: async () => {
    if (!picked) { notify(t("flows.from.none_picked"), "mal"); return false; }
    if (!name.value.trim()) { notify(t("flows.from.need_name"), "mal"); return false; }
    const id = await post("/api/flows/from-project", { repo: picked.ruta, nombre: name.value.trim(), descripcion: description.value.trim() });
    notify(t("flows.from.created"));
    return id;
  } }] });
}
