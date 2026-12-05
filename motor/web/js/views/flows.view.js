// Saved flows: Master-Detail workspace (main view).

import { get, post, catalog } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { t } from "../i18n/index.js";
import { MODOS } from "../flow.js";
import { estado as viewState, guardarPreferencia as savePref } from "./flows.preferences.js";
import { aplicar as apply, desdeProyecto } from "./flows.apply.js";
import { crearListaFlujos as createFlowsList } from "./flows.list.js";
import { crearDetalleFlujos as createFlowsDetail } from "./flows.detail.js";
import { pintarEditorEnLinea as renderInlineEditor } from "./flows.editor.js";

export async function vista(_params, { ir: go, recargar: reload }) {
  const [saved, cat] = await Promise.all([get("/api/flows"), catalog(true)]);
  const allMeta = new Map((cat || []).map((m) => [m.id, m]));
  const titles = (cat || []).map((m) => ({
    id: m.id,
    titulo: m.titulo || m.id,
    descripcion: m.descripcion || "",
    familia: m.familia || "",
  }));
  const systemMeta = (id) => allMeta.get(id) || { id, titulo: id, descripcion: "", familia: "" };
  const systemName = (id) => systemMeta(id).titulo || id;

  let panelMode = saved.length ? "detalle" : "plantillas";
  let draft = null;

  if (saved.length) {
    if (!viewState.seleccionado || !saved.some((g) => g.id === viewState.seleccionado)) {
      viewState.seleccionado = saved[0].id;
    }
  } else {
    viewState.seleccionado = "";
  }

  const importFlow = () => new Promise((resolve) => {
    const input = h("input", { type: "file", accept: ".json,application/json", hidden: true });
    input.addEventListener("change", async () => {
      try {
        const data = JSON.parse(await input.files[0].text());
        const id = await post("/api/flows/import", { datos: data });
        if (id) viewState.seleccionado = id;
        notify(t("flows.imported"));
        reload();
      } catch (e) {
        notify(e instanceof SyntaxError ? t("flows.invalid_file") : e.message, "mal");
      }
      input.remove();
      resolve();
    });
    document.body.append(input);
    input.click();
  });

  const rightNode = h("section", { class: "flujos-detalle-panel", "aria-label": t("flows.detail_aria") });

  let renderList = () => {};
  let renderDetail = () => {};
  let renderTemplates = () => {};
  let renderRight = () => {};

  function openEditor(g = null, { modo = null } = {}) {
    draft = { g, modo };
    panelMode = "editar";
    renderList();
    renderRight();
  }

  function openDetail(id) {
    viewState.seleccionado = id;
    panelMode = "detalle";
    draft = null;
    renderList();
    renderRight();
  }

  const cancelEditing = () => {
    draft = null;
    panelMode = saved.length ? "detalle" : "plantillas";
    renderList();
    renderRight();
  };

  const editorCtx = { derechaNodo: rightNode, titulos: titles, metaSistema: systemMeta, guardados: saved, cancelarEdicion: cancelEditing, recargar: reload };

  const list = createFlowsList({
    guardados: saved, nombreSistema: systemName, titulos: titles, aplicar: apply,
    getPanelModo: () => panelMode,
    abrirDetalle: openDetail, abrirEditor: openEditor, recargar: reload,
  });
  ({ pintarLista: renderList } = list);

  const detail = createFlowsDetail({
    guardados: saved, titulos: titles, metaSistema: systemMeta, nombreSistema: systemName,
    derechaNodo: rightNode, estado: viewState, aplicar: apply, abrirEditor: openEditor, ir: go, recargar: reload,
    opcionesFlujo: list.opcionesFlujo,
  });
  ({ pintarDetalle: renderDetail, pintarPlantillas: renderTemplates } = detail);

  renderRight = () => {
    if (panelMode === "editar") {
      renderInlineEditor(editorCtx, draft?.g || null, draft?.modo || null);
      return;
    }
    if (!saved.length || panelMode === "plantillas") {
      renderTemplates();
      return;
    }
    const g = saved.find((x) => x.id === viewState.seleccionado) || saved[0];
    if (g) viewState.seleccionado = g.id;
    renderDetail(g);
  };

  const search = h("input", {
    type: "search",
    class: "flujos-buscar",
    value: viewState.texto,
    placeholder: t("flows_view.search"),
    "aria-label": t("flows_view.search_aria"),
  });
  const sortSelect = h("select", { class: "flujos-orden", "aria-label": t("flows_view.sort_aria") },
    [["nombre", "flows_view.sort.az"], ["recientes", "flows_view.sort.recent"], ["sistemas", "flows_view.sort.most"]]
      .map(([v, key]) => h("option", { value: v, text: t(key), selected: viewState.orden === v })));

  let body;
  const toggleListBtn = h("button", {
    type: "button",
    class: `boton pequeno solo-icono flujos-toggle-lista${viewState.listaColapsada ? " colapsada" : ""}`,
    title: viewState.listaColapsada ? t("flows_view.show_list") : t("flows_view.hide_list"),
    "aria-label": viewState.listaColapsada ? t("flows_view.show_list") : t("flows_view.hide_list"),
    "aria-expanded": String(!viewState.listaColapsada),
    onclick: () => toggleList(!viewState.listaColapsada),
  }, icon("plegar"));

  function toggleList(collapse) {
    viewState.listaColapsada = Boolean(collapse);
    savePref("lista-colapsada", viewState.listaColapsada ? "1" : "0");
    body?.classList.toggle("lista-colapsada", viewState.listaColapsada);
    toggleListBtn.classList.toggle("colapsada", viewState.listaColapsada);
    const label = viewState.listaColapsada ? t("flows_view.show_list") : t("flows_view.hide_list");
    toggleListBtn.title = label;
    toggleListBtn.setAttribute("aria-label", label);
    toggleListBtn.setAttribute("aria-expanded", String(!viewState.listaColapsada));
  }

  const topBar = h("div", { class: "flujos-cabecera-compacta" },
    h("div", { class: "flujos-barra-izq" }, toggleListBtn, search, sortSelect),
    h("div", { class: "flujos-barra-der" },
      button(t("flows_detail.from_project"), async () => {
        const id = await desdeProyecto();
        if (id) { viewState.seleccionado = id; reload(); }
      }, { class: "pequeno", icono: "proyectos", titulo: t("flows_view.from_project_tip") }),
      button(t("flows_view.import"), importFlow, { class: "pequeno", icono: "subir", titulo: t("flows_view.import_tip") }),
      button(t("flows_view.new"), () => openEditor(null), { class: "primario pequeno", icono: "mas" })));

  const filterBar = h("div", { class: "flujos-filtros-fila" });
  const count = (modo) => saved.filter((g) => !modo || (g.flujo?.modo || "manual") === modo).length;
  function renderFilters() {
    const items = [["", t("projects.filter.all")], ...Object.entries(MODOS).map(([id, m]) => [id, m.titulo])]
      .filter(([id]) => !id || count(id));
    clear(filterBar,
      h("div", { class: "proyectos-pildoras", role: "radiogroup", "aria-label": t("flows_view.filter_mode") },
        ...items.map(([id, label]) => h("button", {
          type: "button",
          class: "proyecto-pildora",
          role: "radio",
          "aria-pressed": String(viewState.modo === id),
          "aria-checked": String(viewState.modo === id),
          onclick: () => { viewState.modo = id; renderFilters(); renderList(); },
        }, h("span", { text: label }), h("span", { class: "proyecto-pildora-num", text: String(count(id)) })))),
      (viewState.texto || viewState.modo)
        ? h("button", { type: "button", class: "enlace", text: t("flows_view.clear"), onclick: () => {
          viewState.texto = ""; viewState.modo = ""; search.value = ""; renderFilters(); renderList();
        } })
        : null);
  }

  search.addEventListener("input", () => { viewState.texto = search.value; renderFilters(); renderList(); });
  sortSelect.addEventListener("change", () => { viewState.orden = sortSelect.value; savePref("orden", sortSelect.value); renderList(); });

  renderFilters();
  renderList();
  renderRight();

  body = h("div", { class: `flujos-workspace${viewState.listaColapsada ? " lista-colapsada" : ""}` },
    h("aside", { class: "flujos-lista-panel", "aria-label": t("flows_view.list_aria") },
      filterBar,
      list.listaNodo),
    rightNode);

  return h("div", { class: "vista-flujos" }, topBar, body);
}
