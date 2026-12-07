// Systems: catalog (local, web, trash, archived).

import { get, post } from "../api.js";
import { h, clear, button, empty, notify, icon } from "../ui.js";
import { FAMILIAS } from "./creator-editor.js"; // creator-editor.js: migrated in a later batch
import {
  ROOT_ID, ALL_ID, TRASH_ID, stripAccents, byTitle,
  readPrefs, savePrefs,
} from "./my-systems.prefs.js";
import { createSystemsDialogs } from "./my-systems.dialogs.js";
import { createSystemsActions } from "./my-systems.actions.js";
import { createSystemsTree } from "./my-systems.tree.js";
import { createSystemCard } from "./my-systems.card.js";
import { renderTrash } from "./my-systems.trash.js";
import { t } from "../i18n/index.js";

export async function vista(params, { ir: go }) {
  let data = await get("/api/my-systems");
  let projects = [];
  let drafts = null;
  const pref = { orden: "manual", plegadas: [], ...readPrefs() };
  let active = params.carpeta || pref.carpeta || ALL_ID;
  const filters = { texto: "", familia: "", archivo: "" };
  const picked = new Set();
  let dragging = null;

  get("/api/projects").then((l) => { projects = l || []; render(); }).catch(() => {});

  const folderById = (id) => data.carpetas.find((c) => c.id === id);
  const childrenOf = (parent) => data.carpetas.filter((c) => (c.padre || null) === parent);
  const folderPath = (id) => {
    const parts = [];
    for (let c = folderById(id); c; c = folderById(c.padre)) parts.unshift(c.nombre);
    return parts;
  };
  const ancestorsOf = (id) => {
    const out = [];
    for (let c = folderById(id); c; c = folderById(c.padre)) out.unshift(c);
    return out;
  };
  const descendantsOf = (id) => {
    const out = new Set();
    const pending = [id];
    while (pending.length) for (const c of childrenOf(pending.pop())) if (!out.has(c.id)) { out.add(c.id); pending.push(c.id); }
    return out;
  };
  const installedIn = (id) => {
    const list = projects.filter((p) => p.existe && (p.sistemas || []).includes(id)).map((p) => p.nombre);
    return list.length ? list : (data.sistemas.find((s) => s.id === id)?.instalado || []);
  };
  const folderLabel = (id) => (id ? `\u00AB${folderPath(id).join(" / ")}\u00BB` : `\u00AB${t("projects.folder.none")}\u00BB`);
  const countIn = (id) => data.sistemas.filter((s) => (s.carpeta || null) === id).length;

  async function reload(fresh) {
    data = fresh && fresh.sistemas ? fresh : await get("/api/my-systems");
    if (active !== ALL_ID && active !== ROOT_ID && active !== TRASH_ID && !folderById(active)) active = ALL_ID;
    for (const id of [...picked]) if (!data.sistemas.some((s) => s.id === id)) picked.delete(id);
    render();
  }
  const change = async (apiPath, body, message) => {
    await post(apiPath, body);
    await reload();
    if (message) notify(message);
  };
  const move = (ids, target, before = null) => {
    const changes = ids.some((id) => (data.sistemas.find((s) => s.id === id)?.carpeta || null) !== (target || null));
    return change("/api/my-systems/move", { ids, carpeta: target || null, antes: before },
      changes ? t("my_systems.view.moved", { name: ids.length === 1 ? ids[0] : t("tool.library.count", { count: ids.length }), folder: folderLabel(target) }) : "");
  };
  const moveFolder = (id, parent) => change("/api/my-systems/folder", { accion: "mover", id, padre: parent || null },
    parent ? t("my_systems.view.folder_moved", { folder: folderLabel(parent) }) : t("my_systems.view.folder_moved_root"));

  const content = h("div", { class: "mis-sistemas-contenido" });
  const zone = h("div", { class: `mis-sistemas${pref.arbolColapsado ? " arbol-colapsado" : ""}` }, content);

  function draggable(el, tipo, value) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      dragging = { tipo, valor: tipo === "sistema" && picked.has(value) && picked.size > 1 ? [...picked] : value };
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(value));
      el.classList.add("arrastrando");
      zone.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      dragging = null;
      el.classList.remove("arrastrando");
      zone.classList.remove("arrastrando-sistema", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  function droppable(el, accepts, onDrop) {
    el.addEventListener("dragover", (e) => {
      if (!dragging || !accepts(dragging)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!dragging || !accepts(dragging)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = dragging;
      dragging = null;
      Promise.resolve(onDrop(a)).catch((err) => notify(err.message || String(err), "mal"));
    });
  }
  const idsOf = (a) => (Array.isArray(a.valor) ? a.valor : [a.valor]);
  const acceptsInFolder = (target) => (a) => (a.tipo === "sistema")
    || (a.tipo === "carpeta" && a.valor !== target && !descendantsOf(a.valor).has(target) && (folderById(a.valor)?.padre || null) !== target);
  const dropInFolder = (target) => (a) => (a.tipo === "sistema" ? move(idsOf(a), target) : moveFolder(a.valor, target));

  async function fetchDrafts() {
    if (drafts) return drafts;
    try {
      const account = await get("/api/account");
      drafts = account?.tipo === "sesion" ? await get("/api/creator/drafts") : [];
    } catch { drafts = []; }
    return drafts;
  }

  const dialogs = createSystemsDialogs({
    data, reload, change, move, moveFolder, childrenOf, descendantsOf,
  });
  const { moveDialog } = dialogs;

  const actions = createSystemsActions({
    data, projects,
    setProjects: (p) => { projects = p; },
    reload, render: () => render(), picked, installedIn, fetchDrafts, go, moveDialog,
  });

  const treeUi = createSystemsTree({
    data, pref, getActive: () => active, setActive: (id) => { active = id; }, picked, render: () => render(),
    childrenOf, countIn, droppable, draggable, acceptsInFolder, dropInFolder,
    dialogs, folderById,
  });
  zone.append(treeUi.arbol);

  const selectionBar = h("div", { class: "barra-seleccion", hidden: true });
  function renderSelection() {
    selectionBar.hidden = !picked.size;
    if (!picked.size) return;
    clear(selectionBar, h("b", { text: t("my_systems.view.selected", { count: picked.size }) }),
      button(t("my_systems.card.move_to"), () => moveDialog([...picked]), { class: "pequeno", icono: "carpeta" }),
      button(t("my_systems.actions.archive"), () => actions.archivar([...picked], true), { class: "pequeno", icono: "lista", title: t("my_systems.view.archive_tip") }),
      button(t("my_systems.actions.remove_menu"), () => actions.eliminar([...picked]), { class: "pequeno peligro", icono: "basura" }),
      button(t("my_systems.view.clear_selection"), () => { picked.clear(); render(); }, { class: "fantasma pequeno" }));
  }

  const { tarjeta: cardFn } = createSystemCard({
    getActive: () => active, filters, path: folderPath, installedIn, picked, renderSelection, draggable, droppable, idsOf,
    move, moveDialog, mainAction: actions.accionPrincipal, systemMenu: actions.opcionesSistema,
    go, fetchFromWeb: actions.traer, openInEditor: actions.editarEnEditor, notify,
  });

  const matches = (s) => (!filters.familia || s.familia === filters.familia)
    && (!filters.archivo
      || (filters.archivo === "archivados" && s.archivado)
      || (filters.archivo === "taller" && !s.archivado && s.estado !== "papelera")
      || (["local", "web", "papelera"].includes(filters.archivo) && s.estado === filters.archivo))
    && (!filters.texto || `${s.titulo} ${stripAccents(s.titulo)} ${s.id} ${s.descripcion}`.toLowerCase().includes(filters.texto));
  function sortSystems(list) {
    if (pref.orden === "titulo") return [...list].sort(byTitle);
    if (pref.orden === "estado") return [...list].sort((a, b) => b.errores.length - a.errores.length || byTitle(a, b));
    if (pref.orden === "familia") return [...list].sort((a, b) => a.familia.localeCompare(b.familia) || byTitle(a, b));
    return list;
  }

  const search = h("input", { type: "search", class: "sistemas-buscar", placeholder: t("my_systems.view.search_placeholder"), "aria-label": t("my_systems.view.search_aria") });
  search.addEventListener("input", () => { filters.texto = search.value.trim().toLowerCase(); render(); });
  const familySelect = h("select", { class: "sistemas-sel", "aria-label": t("my_systems.view.family_aria") }, h("option", { value: "", text: t("my_systems.view.families") }),
    Object.entries(FAMILIAS).map(([v, label]) => h("option", { value: v, text: label })));
  familySelect.addEventListener("change", () => { filters.familia = familySelect.value; render(); });
  const sortSelect = h("select", { class: "sistemas-sel", "aria-label": t("projects.sort_aria") },
    [["manual", "projects.sort.manual"], ["titulo", "my_systems.view.sort.title"], ["estado", "my_systems.view.sort.pending"], ["familia", "my_systems.view.sort.family"]]
      .map(([v, key]) => h("option", { value: v, selected: v === pref.orden, text: t(key) })));
  sortSelect.addEventListener("change", () => { pref.orden = sortSelect.value; savePrefs(pref); render(); });
  const stateSelect = h("select", { class: "sistemas-sel", "aria-label": t("projects.filter_aria") },
    [["", "projects.filter.all"], ["taller", "my_systems.view.state.visible"], ["archivados", "my_systems.view.state.archived"], ["local", "my_systems.view.state.device"], ["web", "my_systems.view.state.web"], ["papelera", "my_systems.trash"]].map(([v, key]) => h("option", { value: v, text: t(key) })));
  stateSelect.addEventListener("change", () => { filters.archivo = stateSelect.value; render(); });

  const showTreeBtn = h("button", {
    type: "button",
    class: "boton pequeno arbol-mostrar-btn",
    title: t("my_systems.view.show_tree"),
    onclick: () => toggleTree(false),
  }, icon("carpeta"), h("span", { text: t("my_systems.tree.title") }));

  function toggleTree(collapse) {
    pref.arbolColapsado = Boolean(collapse);
    savePrefs(pref);
    zone.classList.toggle("arbol-colapsado", pref.arbolColapsado);
    showTreeBtn.hidden = !pref.arbolColapsado;
  }
  showTreeBtn.hidden = !pref.arbolColapsado;
  treeUi.bindAlternarArbol(toggleTree);

  const topBar = h("div", { class: "sistemas-cabecera-compacta" },
    h("div", { class: "sistemas-barra-izq" }, search, familySelect, stateSelect, sortSelect),
    h("div", { class: "sistemas-barra-der" },
      button(t("projects.new_folder"), () => dialogs.newFolder(folderById(active) ? active : null), { class: "pequeno", icono: "carpeta" }),
      button(t("home.create_system"), () => go("creador"), { class: "primario pequeno", icono: "mas" }),
      showTreeBtn));

  function render() {
    treeUi.pintarArbol();

    if (active === TRASH_ID) {
      const body = h("div", { class: "pila" });
      clear(content,
        h("div", { class: "fila separada sistemas-subtitulo-fila" },
          h("h2", {}, icon("basura"), " ", t("my_systems.trash"))),
        body);
      renderTrash(body, reload).catch((e) => clear(body, h("div", { class: "banda mal", text: e.message })));
      return;
    }

    const filtering = Boolean(filters.texto || filters.familia || filters.archivo);
    const inFolder = active === ROOT_ID ? null : active;
    const list = sortSystems(data.sistemas.filter((s) => matches(s) && (filtering || active === ALL_ID || (s.carpeta || null) === inFolder)));
    const manual = pref.orden === "manual" && !filtering && active !== ALL_ID;
    const title = active === ALL_ID ? t("my_systems.view.all_title") : active === ROOT_ID ? t("projects.folder.none") : folderPath(active).join(" / ");
    const subfolders = active === ALL_ID || filtering ? [] : childrenOf(inFolder);
    const titleNode = folderById(active)
      ? h("div", { class: "migas sistemas-titulo-unico" },
        h("button", { type: "button", class: "enlace", text: t("nav.systems"), onclick: () => treeUi.elegir(ALL_ID) }),
        ancestorsOf(active).map((c, i, all) => [h("span", { class: "tenue", text: "/" }), i === all.length - 1 ? h("b", { text: c.nombre })
          : h("button", { type: "button", class: "enlace", text: c.nombre, onclick: () => treeUi.elegir(c.id) })]))
      : h("h2", { text: title });
    const body = list.length || subfolders.length ? h("div", { class: "rejilla" },
      subfolders.map((c) => {
        const folderCard = h("button", { type: "button", class: "tarjeta carpeta-tarjeta", onclick: () => treeUi.elegir(c.id) },
          icon("carpeta"), h("span", { class: "nodo-nombre", text: c.nombre }), h("span", { class: "contador", text: String(countIn(c.id)) }));
        droppable(folderCard, acceptsInFolder(c.id), dropInFolder(c.id));
        return folderCard;
      }),
      list.map((s) => cardFn(s, manual)))
      : (data.sistemas.length ? h("div", { class: "soltar-aqui sistemas-vacio-lleno", text: filtering ? t("my_systems.view.no_match") : t("my_systems.view.empty_folder") })
        : empty(t("my_systems.view.empty_title"), t("my_systems.view.empty_text"), button(t("home.create_system"), () => go("creador"), { class: "primario", icono: "mas" })));
    if (!list.length && data.sistemas.length && !filtering && active !== ALL_ID) droppable(body, acceptsInFolder(inFolder), dropInFolder(inFolder));
    clear(content,
      h("div", { class: "fila separada sistemas-subtitulo-fila" },
        titleNode,
        h("span", { class: "tenue sistemas-cuenta", text: filtering ? t("my_systems.view.count_of", { shown: list.length, total: data.sistemas.length }) : t("tool.library.count", { count: list.length }) })),
      selectionBar,
      h("div", { class: "sistemas-scroll" },
        body,
        manual && list.length > 1 ? h("p", { class: "tenue pista", text: t("my_systems.view.drag_hint") }) : null));
    renderSelection();
  }

  render();
  return h("div", { class: "sistemas-vista" }, topBar, zone);
}
