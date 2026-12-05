// Project rows and folder sections.

import { h, button, icon, menu } from "../ui.js";
import { MODOS } from "../flow.js";
import { projectStatus, monogram } from "./projects.card.js";
import { colorClass, colorStyle } from "./projects.colors.js";
import { t } from "../i18n/index.js";

const NO_FOLDER = "_sin";

export function createProjectsOrganizer(ctx) {
  const {
    ir: go, org, pref, filtering, folderOf, move, change,
    draggable, droppable, agentsOf, systemTitle,
    projectMenu, folderMenu, iconButton, remove,
  } = ctx;

  function stateClass(p) {
    if (!p.existe || p.alterados) return "mal";
    if (p.actualizables) return "aviso";
    if (!p.sistemas.length) return "vacio";
    return "bien";
  }

  function stateText(p) {
    if (!p.existe) return t("projects.state.folder_missing");
    if (p.alterados) return t("projects.badge.altered", { count: p.alterados });
    if (p.actualizables) return t("projects.badge.updates", { count: p.actualizables });
    if (!p.sistemas.length) return t("projects.no_systems");
    return t("projects.state.up_to_date");
  }

  function systemsBlock(p) {
    if (!p.sistemas.length) return h("span", { class: "proyecto-meta-vacio", text: t("projects.state.no_systems_short") });
    const shown = p.sistemas.slice(0, 3);
    const rest = p.sistemas.length - shown.length;
    return h("span", { class: "proyecto-sistemas-linea", "aria-label": t("projects.state.systems_aria") },
      ...shown.map((id, idx) => {
        const name = systemTitle.get(id) || id;
        return [
          idx > 0 ? h("span", { class: "proyecto-meta-sep", "aria-hidden": "true", text: "\u00B7" }) : null,
          h("button", {
            type: "button",
            class: "proyecto-sistema-enlace",
            title: t("projects.state.view_in_editor", { name: name }),
            onclick: (e) => {
              e.stopPropagation();
              go("editor", { repo: p.ruta, sistema: `inst:${p.ruta}:${id}` });
            },
          }, name),
        ];
      }),
      rest > 0 ? h("span", { class: "proyecto-sistema-mas", text: `+${rest}` }) : null);
  }

  function agentsBlock(p) {
    const own = agentsOf(p);
    if (!own.length) return null;
    return h("div", { class: "proyecto-agentes", title: t("projects.state.linked_agents", { list: own.map((a) => a.nombre).join(", ") }) },
      ...own.map((a) => h("span", { class: "proyecto-agente-mono", title: a.nombre, text: monogram(a.nombre) })));
  }

  function card(p, folderName) {
    const open = () => go("proyecto", { ruta: p.ruta });
    const openEditor = (e) => { e.stopPropagation(); go("editor", { repo: p.ruta }); };
    const agentsNode = agentsBlock(p);
    const state = stateClass(p);
    const stateLabel = stateText(p);
    const showDiskGroup = p.grupo && (!folderName || p.grupo.toLowerCase() !== folderName.toLowerCase());
    const needsAlert = !p.existe || p.alterados > 0 || p.actualizables > 0;

    const editBtn = p.existe ? h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: t("home.open_editor"),
      "aria-label": t("projects.state.open_in_editor_aria", { name: p.nombre }),
      onclick: openEditor,
    }, icon("editar")) : null;

    const menuBtn = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: t("projects.state.options_of", { name: p.nombre }),
      "aria-label": t("projects.state.options_of", { name: p.nombre }),
      "aria-haspopup": "menu",
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, projectMenu(p)); },
    }, icon("puntos"));

    const el = h("article", {
      class: `proyecto proyecto-fila estado-${state}${p.existe ? " clicable" : ""}`,
      "aria-label": p.nombre,
      title: `${p.nombre} \u00B7 ${stateLabel}${p.modo ? ` \u00B7 ${MODOS[p.modo]?.titulo || p.modo}` : ""}\n${p.ruta}`,
    },
      h("span", { class: "asa", title: t("flow.editor.drag_hint"), "aria-hidden": "true" }, icon("asa")),
      h("span", { class: `proyecto-punto estado-${state}`, title: stateLabel, "aria-hidden": "true" }),
      h("div", { class: "proyecto-fila-centro" },
        h("div", { class: "proyecto-fila-linea1" },
          h("strong", { class: "proyecto-fila-nombre", text: p.nombre }),
          showDiskGroup ? h("span", { class: "proyecto-fila-disco", text: p.grupo }) : null),
        h("div", { class: "proyecto-fila-linea2" },
          systemsBlock(p),
          p.error ? h("span", { class: "proyecto-meta-error", text: `\u00B7 ${p.error}` }) : null)),
      h("div", { class: "proyecto-fila-der" },
        needsAlert ? projectStatus(p) : null,
        agentsNode,
        p.existe
          ? h("div", { class: "proyecto-fila-acciones" }, editBtn, menuBtn)
          : h("div", { class: "proyecto-fila-acciones" },
            button(t("agents.remove"), (e) => { e?.stopPropagation?.(); remove(p); }, { class: "fantasma pequeno" }),
            menuBtn)));

    if (p.existe) {
      el.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        open();
      });
    }
    draggable(el, "proyecto", p.ruta);
    droppable(el, (a) => a.tipo === "proyecto" && a.valor !== p.ruta,
      (a) => move([a.valor], folderOf(p), pref.orden === "manual" ? p.ruta : null));
    return el;
  }

  function section(c, ps) {
    const key = c?.id || NO_FOLDER;
    const collapsed = pref.plegadas.includes(key) && !filtering();
    const toggle = () => {
      pref.plegadas = collapsed ? pref.plegadas.filter((x) => x !== key) : [...pref.plegadas, key];
      ctx.savePrefs(pref);
      ctx.render();
    };
    const folderName = c ? c.nombre : "";
    const body = ps.length ? h("div", { class: "carpeta-lista" }, ps.map((p) => card(p, folderName)))
      : h("div", { class: "soltar-aqui", text: filtering() ? t("projects.folder.no_match") : t("projects.folder.empty_drop") });
    const color = c?.color || "gris";
    const head = h("div", { class: "carpeta-cabeza" },
      c ? h("span", { class: "asa", title: t("projects.folder.drag_sort"), "aria-hidden": "true" }, icon("asa")) : null,
      h("button", { type: "button", class: "carpeta-plegar", "aria-expanded": String(!collapsed), onclick: toggle },
        h("span", { class: `chevron ${collapsed ? "plegado" : ""}` }, icon("abajo")),
        h("span", { class: `punto grande ${colorClass(color)}`, style: colorStyle(color) }),
        h("span", { class: "carpeta-nombre", text: c ? c.nombre : t("projects.folder.none") }),
        h("span", { class: "contador", text: String(ps.length) })),
      c ? iconButton("puntos", t("projects.folder.options_of", { name: c.nombre }), (b) => menu(b, folderMenu(c, ps))) : null);
    const el = h("section", { class: `carpeta ${colorClass(color)} ${c ? "" : "sin-carpeta"}`, style: c ? colorStyle(color) : null, "aria-label": c ? t("projects.folder.aria", { name: c.nombre }) : t("projects.folder.none") },
      head, collapsed ? null : body);
    if (c) draggable(head, "carpeta", c.id);
    droppable(el, (a) => a.tipo === "proyecto" || (a.tipo === "carpeta" && c && a.valor !== c.id), (a) => {
      if (a.tipo === "proyecto") return move([a.valor], c?.id || null);
      const ids = org.carpetas.map((x) => x.id).filter((x) => x !== a.valor);
      ids.splice(ids.indexOf(c.id), 0, a.valor);
      return change("/api/organization/folders/reorder", { ids });
    });
    return el;
  }

  return { card, section };
}
