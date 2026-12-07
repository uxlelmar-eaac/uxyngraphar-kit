// One project: its systems (install, update, repair, remove) and the memories, flow, health and options tabs.

import { get, post, catalog, baseName } from "../api.js";
import { t } from "../i18n/index.js";
import { h, clear, button, badge, confirm, notify, dialog, tabs, empty } from "../ui.js";
import { pestanaFlujo as flowTab, pestanaSalud as healthTab, pestanaOpciones as optionsTab } from "./project-tabs.js";
import { pestanaMemorias as memoriesTab } from "./project-memories.js";
import { interruptorGit as gitSwitch } from "./github.js";

export async function vista(params, nav) {
  const path = params.ruta;
  if (!path) { nav.ir("proyectos"); return h("div"); }
  const state = await get("/api/repo/status", { repo: path });
  const git = await gitSwitch(state.ruta, state.registrado);
  const ctx = { ruta: path, estado: state, ...nav };
  const body = h("div");
  const select = (id) => {
    const painters = { sistemas: systemsTab, memorias: memoriesTab, flujo: flowTab, salud: healthTab, opciones: optionsTab };
    clear(body, h("div", { class: "cargando" }, t("common.loading")));
    Promise.resolve(painters[id](ctx)).then((n) => clear(body, n)).catch((e) => clear(body, h("div", { class: "banda mal", text: e.message })));
  };
  const head = h("div", { class: "cabecera" }, h("div", {},
    h("div", { class: "migas" }, h("a", { href: "#/proyectos", text: t("project.crumb") }), " / ", baseName(path)),
    h("h1", { text: state.nombre }), h("p", {}, h("code", { text: state.ruta })), git));
  const notRegistered = !state.registrado ? h("div", { class: "banda acento", style: "margin-bottom:16px" }, t("project.not_registered"),
    h("span", { class: "espacio" }), button(t("project.add_to_list"), async () => { await post("/api/projects/add", { rutas: [state.ruta] }); notify(t("project.added")); nav.recargar(); }, { class: "primario pequeno" })) : null;
  const initial = params.pestana || "sistemas";
  select(initial);
  return h("div", {}, head, notRegistered,
    tabs([["sistemas", t("project.tab.systems")], ["memorias", state.memorias_propuestas ? t("project.tab.memories_count", { count: state.memorias_propuestas }) : t("project.tab.memories")], ["flujo", t("project.tab.flow")], ["salud", t("project.tab.health")], ["opciones", t("project.tab.options")]], select, initial), body);
}

async function systemsTab(ctx) {
  const { ruta: path, estado: state, recargar: reload } = ctx;
  const cat = await catalog();
  const installed = new Set(state.sistemas.map((p) => p.id));
  const pending = state.sistemas.filter((p) => p.actualizable || !p.integro);

  const update = (ids) => async () => {
    const done = await post("/api/repo/update", { repo: path, ids });
    notify(done.length ? t("project.updated", { count: done.length }) : t("project.all_up_to_date"));
    reload();
  };
  const remove = (p) => async () => {
    const r = await confirm({ title: t("project.remove_title", { name: p.titulo }), text: t("project.remove_text"),
      yes: t("project.remove_yes"), danger: true, checkbox: t("project.remove_work_box") });
    if (!r) return;
    await post("/api/repo/remove", { repo: path, id: p.id, con_trabajo: r.casilla, confirmar: state.nombre });
    notify(t("project.removed", { name: p.titulo }));
    reload();
  };

  // Author report (Phase 8): always with a preview of what leaves the device before sending.
  const report = (p) => async () => {
    const name = p.titulo || p.id;
    const kind = h("select", {}, h("option", { value: "problema", text: t("project.report.kind.problem") }),
      h("option", { value: "mejora", text: t("project.report.kind.improvement") }), h("option", { value: "duda", text: t("project.report.kind.doubt") }));
    const text = h("textarea", { class: "corto", rows: "6", placeholder: t("project.report.placeholder") });
    const payload = () => ({ ref: p.id, tipo: kind.value, texto: text.value, repo: path });
    const content = h("div", { class: "pila" },
      h("p", { class: "tenue", text: t("project.report.intro", { name: name }) }),
      h("label", { class: "campo" }, t("project.report.type_label"), kind), h("label", { class: "campo" }, t("project.report.text_label"), text));
    const preview = await dialog({ title: t("project.report.title", { name: name }), content,
      actions: [{ text: t("project.report.preview_btn"), class: "primario", action: () => post("/api/reports/preview", payload()) }] });
    if (!preview) return;
    const r = await dialog({ title: t("project.report.preview_title"), content: h("pre", { text: preview.vista_previa }),
      actions: [{ text: t("project.report.send_btn"), class: "primario", action: () => post("/api/reports/send", payload()) }] });
    if (r) notify(r.repetido ? t("project.report.sent_dup") : t("project.report.sent"));
  };

  const installedCard = (p) => h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("h3", { text: p.titulo || p.id }),
      !p.integro ? badge(t("project.badge.altered"), "mal") : p.actualizable ? badge(t("project.badge.update", { version: p.catalogo }), "aviso") : badge(t("project.badge.up_to_date"), "bien")),
    h("div", { class: "tenue", text: p.descripcion }),
    h("div", { class: "tenue", text: t("project.version", { version: p.version }) }),
    h("div", { class: "acciones" },
      !p.integro ? button(t("project.repair"), update([p.id]), { class: "primario pequeno" }) : null,
      p.integro && p.actualizable ? button(t("project.update"), update([p.id]), { class: "primario pequeno" }) : null,
      button(t("project.report_author"), report(p), { class: "pequeno", title: t("project.report_author_tip") }),
      button(t("agents.remove"), remove(p), { class: "peligro pequeno" })));

  const picked = new Set();
  const filter = h("input", { type: "search", placeholder: t("project.search_placeholder"), "aria-label": t("project.search_aria") });
  const grid = h("div", { class: "rejilla" });
  const installBtn = button(t("project.install_selected"), async () => {
    if (!picked.size) return notify(t("project.none_picked"), "mal");
    await post("/api/repo/install", { repo: path, ids: [...picked] });
    notify(t("project.installed_count", { count: picked.size }));
    reload();
  }, { class: "primario" });
  const available = cat.filter((m) => !installed.has(m.id) && !(m.errores || []).length);
  const renderAvailable = () => {
    const q = filter.value.trim().toLowerCase();
    grid.replaceChildren(...available.filter((m) => !q || (m.titulo + " " + m.descripcion).toLowerCase().includes(q)).map((m) => {
      const card = h("div", { class: `tarjeta tarjeta-item elegible ${picked.has(m.id) ? "elegido" : ""}`, role: "checkbox", tabindex: "0", "aria-checked": String(picked.has(m.id)) },
        h("div", { class: "fila separada" }, h("h3", { text: m.titulo }), badge(m.familia || "")), h("div", { class: "tenue", text: m.descripcion }));
      const toggle = () => { picked.has(m.id) ? picked.delete(m.id) : picked.add(m.id); installBtn.lastChild.textContent = picked.size ? t("project.install_n", { count: picked.size }) : t("project.install_selected"); renderAvailable(); };
      card.addEventListener("click", toggle);
      card.addEventListener("keydown", (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); toggle(); } });
      return card;
    }));
  };
  filter.addEventListener("input", renderAvailable);
  renderAvailable();

  return h("div", {},
    pending.length ? h("div", { class: "banda aviso", style: "margin-bottom:16px" }, t("project.pending_banner", { count: pending.length }),
      h("span", { class: "espacio" }), button(t("project.update_all"), update([]), { class: "primario pequeno" })) : null,
    h("div", { class: "fila separada" }, h("h2", { text: t("project.installed_title") }), button(t("project.apply_saved"), () => applySaved(ctx), { icono: "flujos" })),
    state.sistemas.length ? h("div", { class: "rejilla" }, state.sistemas.map(installedCard))
      : empty(t("project.empty_title"), t("project.empty_text")),
    h("div", { class: "seccion" }, h("div", { class: "fila separada" }, h("h2", { text: t("project.add_title") }), installBtn),
      available.length ? h("div", { class: "pila" }, h("p", { class: "tenue", text: t("project.pick_hint") }), filter, grid)
        : h("p", { class: "tenue", text: t("project.all_installed") })));
}

// `aplicarGuardado`: legacy Spanish name still imported by an unmigrated view.
export async function applySaved({ ruta: path, recargar: reload, ir: go }) {
  const saved = await get("/api/flows");
  if (!saved.length) {
    const r = await dialog({ title: t("project.no_flows_title"), content: h("p", { text: t("project.no_flows_text") }),
      actions: [{ text: t("project.go_to_flows"), class: "primario" }] });
    if (r) go("flujos");
    return;
  }
  const radios = saved.map((g, i) => h("input", { type: "radio", name: "guardado", value: g.id, checked: i === 0 }));
  const content = h("div", { class: "pila" }, h("p", { class: "tenue", text: t("project.apply_text") }),
    h("ul", { class: "lista desplazable" }, saved.map((g, i) => h("li", {}, h("label", { class: "casilla", style: "flex:1" }, radios[i],
      h("span", {}, h("b", { text: g.nombre }), h("div", { class: "tenue", text: t("tool.library.count", { count: g.sistemas.length }) + (g.descripcion ? ` \u00B7 ${g.descripcion}` : "") })))))));
  const id = await dialog({ title: t("project.apply_title"), content, actions: [{ text: t("project.apply_btn"), class: "primario", action: () => radios.find((r) => r.checked)?.value || false }] });
  if (!id) return;
  const [r] = await post("/api/flows/apply", { id, repos: [path] });
  if (r.error) throw new Error(r.error);
  notify(r.instalados.length ? t("project.applied_count", { count: r.instalados.length }) : t("project.applied"));
  reload();
}

export { applySaved as aplicarGuardado };
