// My projects: list organized in folders.

import { get, post, catalog } from "../api.js";
import { getLocale, t } from "../i18n/index.js";
import { h, clear, header, button, empty, confirm, notify, dialog, icon } from "../ui.js";
import { agregarProyectos } from "../explorer.js";                    // explorer.js: migrated in a later batch
import { quitarProyecto as removeProjectFlow } from "./remove-project.js";
import { colorClass, colorStyle, colorPicker } from "./projects.colors.js";
import { createProjectsOrganizer } from "./projects.organizer.js";

const PREFS_KEY = "uxyn-proyectos";
const EMPTY_ORG = { carpetas: [], proyectos: {}, orden: [] };

const needsAttention = (p) => !p.existe || p.alterados > 0 || p.actualizables > 0;
const severity = (p) => (!p.existe || p.alterados ? 0 : p.actualizables ? 1 : !p.sistemas.length ? 2 : 3);
const byName = (a, b) => a.nombre.localeCompare(b.nombre, getLocale(), { sensitivity: "base" });

function readPrefs() {
  try { return JSON.parse(localStorage.getItem(PREFS_KEY)) || {}; } catch { return {}; }
}
function savePrefs(p) {
  try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch { /* no storage */ }
}

const iconButton = (name, label, action) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": label, title: label, "aria-haspopup": "menu" }, icon(name));
  b.addEventListener("click", () => action(b));
  return b;
};

export async function vista(_params, { ir: go, recargar: reload }) {
  const [projects, savedOrg, connectionsData, cat] = await Promise.all([
    get("/api/projects"),
    get("/api/organization").catch(() => EMPTY_ORG),
    get("/api/connections").catch(() => ({ agentes: [] })),
    catalog(true).catch(() => []),
  ]);
  let org = savedOrg;
  const agentsList = connectionsData?.agentes || [];
  const systemTitle = new Map((cat || []).map((m) => [m.id, m.titulo || m.id]));
  let dragging = null;
  const pref = { orden: "manual", vista: "tarjetas", plegadas: [], ...readPrefs() };
  const filters = { texto: "", estado: "todos" };

  const add = async () => { if ((await agregarProyectos()).length) reload(); };
  if (!projects.length) {
    return h("div", {}, header(t("projects.title"), t("projects.subtitle")),
      empty(t("projects.empty_title"), t("projects.empty_text"),
        button(t("home.add_projects"), add, { class: "primario", icono: "mas" })));
  }

  const meta = (p) => org.proyectos[p.ruta] || { carpeta: null };
  const folderOf = (p) => (org.carpetas.some((c) => c.id === meta(p).carpeta) ? meta(p).carpeta : null);
  const agentsOf = (p) => agentsList.filter((a) => (a.proyectos || []).includes(p.ruta));

  const zone = h("div", { class: "organizador" });
  let render = () => {};

  async function change(path, data, message) {
    org = await post(path, data);
    render();
    if (message) notify(message);
  }
  const move = (paths, folder, before) => {
    const target = org.carpetas.find((c) => c.id === folder);
    const changes = paths.some((r) => (meta({ ruta: r }).carpeta || null) !== (folder || null));
    return change("/api/organization/move", { rutas: paths, carpeta: folder || null, antes: before || null },
      changes ? (target ? t("projects.moved_to", { name: target.nombre }) : t("projects.moved_no_folder")) : "");
  };

  function draggable(el, tipo, value) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      dragging = { tipo, valor: value };
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(value));
      el.classList.add("arrastrando");
      zone.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      dragging = null;
      el.classList.remove("arrastrando");
      zone.classList.remove("arrastrando-proyecto", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  function droppable(el, accepts, onDrop) {
    const overSelf = (e) => dragging?.tipo === "proyecto" && e.target.closest?.(".proyecto.arrastrando");
    el.addEventListener("dragover", (e) => {
      if (!dragging || !accepts(dragging) || overSelf(e)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!dragging || !accepts(dragging) || overSelf(e)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = dragging;
      dragging = null;
      Promise.resolve(onDrop(a)).catch((err) => notify(err.message || String(err), "mal"));
    });
  }

  function editFolder(c) {
    const name = h("input", { type: "text", value: c?.nombre || "", placeholder: t("projects.folder.name_placeholder"), "aria-label": t("projects.folder.name_aria") });
    const color = colorPicker(c?.color || "oro");
    return dialog({ title: c ? t("projects.folder.edit_title", { name: c.nombre }) : t("projects.folder.new_title"),
      content: h("div", { class: "pila" },
        h("p", { class: "tenue", text: t("projects.folder.hint") }),
        h("label", { class: "campo" }, t("flow_tab.name"), name), h("div", { class: "pila" }, h("b", { text: t("projects.folder.color_label") }), color.node)),
      actions: [{ text: c ? t("common.save") : t("projects.folder.create_btn"), class: "primario", action: async () => {
        if (!name.value.trim()) { notify(t("projects.folder.need_name"), "mal"); return false; }
        await change("/api/organization/folder", c ? { accion: "cambiar", id: c.id, nombre: name.value, color: color.value() }
          : { accion: "crear", nombre: name.value, color: color.value() });
        return org.carpetas.find((x) => x.nombre.toLowerCase() === name.value.trim().toLowerCase())?.id || true;
      } }] });
  }

  function pickFolder(p) {
    const options = [{ id: "", nombre: t("projects.folder.none"), color: "gris" }, ...org.carpetas];
    const current = folderOf(p) || "";
    const radios = options.map((c) => h("input", { type: "radio", name: "carpeta-destino", value: c.id, checked: c.id === current }));
    const fresh = h("input", { type: "text", placeholder: t("projects.folder.new_placeholder"), "aria-label": t("projects.folder.new_aria") });
    return dialog({ title: t("projects.folder.move_title", { name: p.nombre }), content: h("div", { class: "pila" },
      h("ul", { class: "lista desplazable" }, options.map((c, i) => h("li", {}, h("label", { class: "casilla carpeta-opcion" },
        radios[i], h("span", { class: `punto ${colorClass(c.color)}`, style: colorStyle(c.color) }), h("span", { text: c.nombre }))))), fresh),
      actions: [{ text: t("projects.folder.move_btn"), class: "primario", action: async () => {
        let target = radios.find((r) => r.checked)?.value || "";
        if (fresh.value.trim()) {
          org = await post("/api/organization/folder", { accion: "crear", nombre: fresh.value.trim(), color: "oro" });
          target = org.carpetas[org.carpetas.length - 1].id;
        }
        await move([p.ruta], target || null);
        return true;
      } }] });
  }

  const remove = async (p) => {
    const r = await removeProjectFlow({ ruta: p.ruta, nombre: p.nombre });
    if (!r) return;
    reload();
  };

  const projectMenu = (p) => [
    p.existe ? { text: t("projects.menu.open"), icono: "flecha", action: () => go("proyecto", { ruta: p.ruta }) } : null,
    p.existe ? { text: t("home.open_editor"), icono: "editar", action: () => go("editor", { repo: p.ruta }) } : null,
    { text: t("projects.menu.move"), icono: "carpeta", action: () => pickFolder(p) },
    { text: t("projects.menu.copy_path"), icono: "copiar", action: async () => {
      try { await navigator.clipboard.writeText(p.ruta); notify(t("options.path_copied")); } catch { notify(p.ruta); }
    } },
    "-",
    { text: t("projects.menu.remove"), icono: "cerrar", danger: true, action: () => remove(p) },
  ];

  const folderMenu = (c, ps) => [
    { text: t("projects.menu.rename_color"), icono: "editar", action: () => editFolder(c) },
    "-",
    { text: t("projects.menu.delete_folder"), icono: "basura", danger: true, action: async () => {
      const ok = await confirm({ title: t("projects.folder.delete_title", { name: c.nombre }), yes: t("projects.folder.delete_btn"),
        text: ps.length ? t("projects.folder.delete_text", { count: ps.length }) : t("projects.folder.delete_text_empty") });
      if (ok) await change("/api/organization/folder", { accion: "borrar", id: c.id }, t("projects.folder.deleted"));
    } },
  ];

  const isFiltering = () => Boolean(filters.texto || filters.estado !== "todos");

  const organizer = createProjectsOrganizer({
    ir: go, org, pref, filtering: isFiltering, folderOf, move, change,
    draggable, droppable, agentsOf, systemTitle,
    projectMenu, folderMenu, iconButton, remove,
    savePrefs, render: () => render(),
  });
  const { section } = organizer;

  function matches(p) {
    if (filters.texto) {
      const systemNames = (p.sistemas || []).map((id) => `${id} ${systemTitle.get(id) || ""}`).join(" ");
      const agentNames = agentsOf(p).map((a) => a.nombre).join(" ");
      const bag = `${p.nombre} ${p.grupo} ${systemNames} ${agentNames}`.toLowerCase();
      if (!bag.includes(filters.texto)) return false;
    }
    if (filters.estado === "atencion") return needsAttention(p);
    if (filters.estado === "al-dia") return !needsAttention(p) && p.sistemas.length > 0;
    if (filters.estado === "sin-sistemas") return p.existe && !p.sistemas.length;
    return true;
  }
  function sortProjects(ps) {
    if (pref.orden === "nombre") return [...ps].sort(byName);
    if (pref.orden === "estado") return [...ps].sort((a, b) => severity(a) - severity(b) || byName(a, b));
    const pos = new Map(org.orden.map((r, i) => [r, i]));
    return [...ps].sort((a, b) => (pos.get(a.ruta) ?? Infinity) - (pos.get(b.ruta) ?? Infinity) || byName(a, b));
  }

  const search = h("input", { type: "search", class: "proyectos-buscar", placeholder: t("projects.search_placeholder"), "aria-label": t("projects.search_aria") });
  search.addEventListener("input", () => { filters.texto = search.value.trim().toLowerCase(); render(); });
  const sortSelect = h("select", { class: "proyectos-orden", "aria-label": t("projects.sort_aria") },
    [["manual", "projects.sort.manual"], ["nombre", "projects.sort.name"], ["estado", "projects.sort.attention"]]
      .map(([v, key]) => h("option", { value: v, selected: v === pref.orden, text: t(key) })));
  sortSelect.addEventListener("change", () => { pref.orden = sortSelect.value; savePrefs(pref); render(); });
  const viewButtons = [["tarjetas", "rejilla", "projects.view.grid"], ["lista", "lista", "projects.view.list"]].map(([v, ic, key]) => {
    const b = h("button", { type: "button", class: "boton pequeno solo-icono", "aria-label": t(key), title: t(key), "aria-pressed": String(pref.vista === v) }, icon(ic));
    b.addEventListener("click", () => {
      pref.vista = v;
      savePrefs(pref);
      for (const x of viewButtons) x.setAttribute("aria-pressed", String(x === b));
      render();
    });
    return b;
  });
  const newFolder = async () => { await editFolder(null); };
  const topBar = h("div", { class: "proyectos-barra-superior" },
    h("div", { class: "proyectos-barra-izq" },
      search,
      sortSelect,
      h("div", { class: "conmutador-vista", role: "group", "aria-label": t("projects.view_aria") }, viewButtons)),
    h("div", { class: "proyectos-barra-der" },
      button(t("projects.new_folder"), newFolder, { class: "pequeno", icono: "carpeta" }),
      button(t("home.add_projects"), add, { class: "primario pequeno", icono: "mas" })));

  const attentionBar = h("div", { class: "proyectos-atencion" });
  function renderAttention() {
    const altered = projects.filter((p) => !p.existe || p.alterados > 0).length;
    const updatable = projects.filter((p) => p.existe && !p.alterados && p.actualizables > 0).length;
    const total = altered + updatable;
    if (!total) {
      clear(attentionBar);
      attentionBar.hidden = true;
      return;
    }
    attentionBar.hidden = false;
    const parts = [];
    if (altered) parts.push(t("projects.attention.altered", { count: altered }));
    if (updatable) parts.push(t("projects.attention.updatable", { count: updatable }));
    const filtered = filters.estado === "atencion";
    clear(attentionBar,
      h("div", { class: `banda ${altered ? "mal" : "aviso"} fila separada` },
        h("span", { text: t("projects.attention.banner", { count: total, parts: parts.join(" \u00B7 ") }) }),
        button(filtered ? t("projects.attention.see_all") : t("projects.attention.filter"), () => {
          filters.estado = filtered ? "todos" : "atencion";
          render();
        }, { class: "pequeno" })));
  }

  const filterBar = h("div", { class: "proyectos-filtros-fila" });
  function renderFilters() {
    const nAttention = projects.filter(needsAttention).length;
    const nUpToDate = projects.filter((p) => !needsAttention(p) && p.sistemas.length > 0).length;
    const nNoSystems = projects.filter((p) => p.existe && !p.sistemas.length).length;
    const states = [
      ["todos", "projects.filter.all", projects.length, ""],
      ["atencion", "projects.filter.attention", nAttention, nAttention ? "alerta" : ""],
      ["al-dia", "projects.filter.up_to_date", nUpToDate, ""],
      ["sin-sistemas", "projects.filter.no_systems", nNoSystems, ""],
    ];
    const statePills = h("div", { class: "proyectos-pildoras", role: "group", "aria-label": t("projects.filter_aria") },
      ...states.map(([val, key, count, tone]) => h("button", {
        type: "button",
        class: `proyecto-pildora${tone ? ` ${tone}` : ""}`,
        "aria-pressed": String(filters.estado === val),
        onclick: () => { filters.estado = val; render(); },
      }, h("span", { text: t(key) }), h("span", { class: "proyecto-pildora-num", text: String(count) }))));

    clear(filterBar,
      statePills,
      isFiltering() ? h("button", { type: "button", class: "enlace", text: t("projects.filter.clear"), onclick: () => {
        filters.texto = search.value = ""; filters.estado = "todos"; render();
      } }) : null);
  }

  render = () => {
    zone.classList.toggle("vista-lista", pref.vista === "lista");
    renderAttention();
    renderFilters();
    const visible = sortProjects(projects.filter(matches));
    const sections = org.carpetas.map((c) => section(c, visible.filter((p) => folderOf(p) === c.id)))
      .filter((s, i) => !isFiltering() || visible.some((p) => folderOf(p) === org.carpetas[i].id));
    const loose = visible.filter((p) => !folderOf(p));
    if (loose.length || (org.carpetas.length && !isFiltering())) sections.push(section(null, loose));
    clear(zone, sections, visible.length ? null
      : h("div", { class: "vacio" }, h("h3", { text: t("projects.no_match_title") }), h("p", { text: t("projects.no_match_text") })));
  };

  render();

  return h("div", { class: "mis-proyectos" },
    h("div", { class: "proyectos-cabecera-compacta" }, topBar, filterBar),
    attentionBar,
    zone);
}
