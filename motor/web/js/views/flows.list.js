// Left panel (master): list of saved flows.

import { get, post } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, clear, button, confirm, notify, downloadJSON, icon, menu } from "../ui.js";
import { MODOS } from "../flow.js";
import { estado as viewState, systemsText } from "./flows.preferences.js";
import { t } from "../i18n/index.js";

export function crearListaFlujos(ctx) {
  const {
    guardados: saved, nombreSistema: systemName, titulos: titles, aplicar: apply,
    getPanelModo, abrirDetalle: openDetail, abrirEditor: openEditor, recargar: reload,
  } = ctx;

  const listNode = h("div", { class: "flujos-lista-scroll", role: "list" });
  const searchTextOf = (g) => [g.nombre, g.descripcion, ...g.sistemas.map(systemName), MODOS[g.flujo?.modo]?.titulo].join(" ").toLowerCase();

  const flowOptions = (g) => [
    { text: t("flows_list.apply_menu"), icono: "flecha", action: () => apply(g, titles) },
    { text: t("flows_list.edit"), icono: "editar", action: () => openEditor(g) },
    { text: t("flows_list.duplicate"), icono: "copiar", action: async () => {
      const id = await post("/api/flows/duplicate", { id: g.id });
      if (id) viewState.seleccionado = id;
      notify(t("flows_list.duplicated"));
      reload();
    } },
    { text: t("flows_list.export"), icono: "descargar", action: async () => downloadJSON(`${g.id}.uxyngraphar-flow.json`, await get("/api/flows/export", { id: g.id })) },
    "-",
    { text: t("flows_list.delete"), icono: "basura", danger: true, action: async () => {
      if (!(await confirm({ title: t("flows_list.delete_title", { name: g.nombre }), text: t("flows_list.delete_text"), yes: t("flows_list.delete_yes"), danger: true }))) return;
      await post("/api/flows/delete", { id: g.id });
      if (viewState.seleccionado === g.id) viewState.seleccionado = "";
      notify(t("flows_list.deleted"));
      reload();
    } },
  ];

  function flowRow(g) {
    const mode = MODOS[g.flujo?.modo] || MODOS.manual;
    const active = getPanelModo() === "detalle" && viewState.seleccionado === g.id;
    const menuBtn = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: t("projects.state.options_of", { name: g.nombre }),
      "aria-label": t("projects.state.options_of", { name: g.nombre }),
      "aria-haspopup": "menu",
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, flowOptions(g)); },
    }, icon("puntos"));

    return h("article", {
      class: `flujo-fila tono-${mode.tono}${active ? " activo" : ""}`,
      role: "listitem",
      onclick: () => openDetail(g.id),
    },
      h("span", { class: "flujo-fila-punto", title: mode.titulo, "aria-hidden": "true" }),
      h("div", { class: "flujo-fila-centro" },
        h("strong", { class: "flujo-fila-nombre", text: g.nombre }),
        h("div", { class: "flujo-fila-meta" },
          h("span", { class: "flujo-fila-modo", text: mode.titulo }),
          h("span", { class: "proyecto-meta-sep", "aria-hidden": "true", text: "\u00B7" }),
          h("span", { text: systemsText(g.sistemas.length) }))),
      menuBtn);
  }

  function renderList() {
    if (!saved.length) {
      clear(listNode,
        h("div", { class: "flujos-lista-vacia" },
          h("p", { class: "tenue", text: t("flows_list.empty") }),
          button(t("flows_list.create_first"), () => openEditor(null), { class: "primario pequeno", icono: "mas" })));
      return;
    }
    const q = viewState.texto.trim().toLowerCase();
    const visible = saved.filter((g) => (!viewState.modo || (g.flujo?.modo || "manual") === viewState.modo) && (!q || searchTextOf(g).includes(q)));
    const cmp = {
      nombre: (a, b) => a.nombre.localeCompare(b.nombre, getLocale(), { sensitivity: "base" }),
      recientes: (a, b) => String(b.actualizado || "").localeCompare(String(a.actualizado || "")),
      sistemas: (a, b) => b.sistemas.length - a.sistemas.length,
    }[viewState.orden] || (() => 0);
    visible.sort(cmp);
    clear(listNode, visible.length
      ? visible.map(flowRow)
      : h("div", { class: "flujos-lista-vacia" },
        h("p", { class: "tenue", text: t("flows_list.no_match") })));
  }

  return { listaNodo: listNode, pintarLista: renderList, opcionesFlujo: flowOptions };
}
