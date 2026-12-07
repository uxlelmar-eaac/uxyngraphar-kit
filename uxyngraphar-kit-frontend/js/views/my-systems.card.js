// Card of a system in the catalog.

import { h, button, badge, icon, menu } from "../ui.js";
import { FAMILIAS } from "./creator-editor.js"; // creator-editor.js: migrated in a later batch
import { ALL_ID, iconButton } from "./my-systems.prefs.js";
import { t } from "../i18n/index.js";

// `crearTarjetaSistema`: legacy Spanish name still imported by an unmigrated view.
export function createSystemCard(ctx) {
  const {
    getActive, filters, path, installedIn, picked, renderSelection, draggable, droppable, idsOf,
    move, moveDialog, mainAction, systemMenu, go, fetchFromWeb, openInEditor, notify,
  } = ctx;

  function state(s) {
    if (s.estado === "web") return badge(t("my_systems.card.web_only"), "acento");
    if (s.estado === "papelera") return badge(t("my_systems.card.in_trash"), "mal");
    if (s.errores.length) return badge(t("my_systems.card.pending", { count: s.errores.length }), "aviso");
    return badge(t("my_systems.card.valid"), "bien");
  }

  function card(s, inManualOrder) {
    const where = installedIn(s.id);
    const mark = h("input", { type: "checkbox", checked: picked.has(s.id), "aria-label": t("my_systems.card.pick_aria", { name: s.titulo }) });
    mark.addEventListener("change", () => { if (mark.checked) picked.add(s.id); else picked.delete(s.id); renderSelection(); el.classList.toggle("elegido", mark.checked); });
    const el = h("article", { class: `tarjeta tarjeta-item sistema-mio ${picked.has(s.id) ? "elegido" : ""}`, "data-id": s.id },
      h("div", { class: "proyecto-cabeza" },
        h("label", { class: "elegir-sistema" }, mark),
        h("span", { class: "asa", title: t("my_systems.card.drag_hint"), "aria-hidden": "true" }, icon("asa")),
        h("div", { class: "proyecto-titulo" }, h("h3", { text: s.titulo }), h("code", { class: "tenue", text: s.id })),
        iconButton("puntos", t("projects.state.options_of", { name: s.titulo }), (b) => menu(b, systemMenu(s)))),
      h("div", { class: "proyecto-estado" }, state(s),
        s.estado === "local" ? badge(t("my_systems.card.local"), "bien") : null,
        s.web && s.estado !== "web" ? badge(t("home.badge.web"), "acento") : null,
        s.publicado ? badge(t("home.badge.market"), "acento") : null,
        s.estado === "local" && s.implementado === true ? badge(t("my_systems.card.implemented"), "bien") : null,
        s.estado === "local" && s.implementado === false && !s.errores.length ? badge(t("my_systems.card.skeleton"), "aviso") : null,
        s.archivado ? badge(t("my_systems.card.archived"), "nota") : null,
        s.familia ? badge(FAMILIAS[s.familia] ? t(FAMILIAS[s.familia]) : s.familia) : null,
        s.version ? h("span", { class: "tenue", text: `v${s.version}` }) : null),
      s.descripcion ? h("p", { class: "tenue descripcion-corta", text: s.descripcion }) : null,
      h("div", { class: "tenue detalle-sistema" },
        getActive() === ALL_ID || filters.texto ? h("span", {}, icon("carpeta"), s.carpeta ? path(s.carpeta).join(" / ") : t("projects.folder.none")) : null,
        where.length ? h("span", { title: where.join(", ") }, icon("proyectos"), t("my_systems.card.installed_in", { count: where.length })) : null),
      h("div", { class: "acciones" },
        mainAction(s),
        s.estado === "local" ? button(t("my_systems.card.review"), () => go("editor", { sistema: s.id, vista: "revisar" }), { class: "pequeno", icono: "lista", title: t("my_systems.card.review_tip") }) : null,
        button(t("my_systems.card.move_to"), () => moveDialog([s.id]), { class: "pequeno", icono: "carpeta" })));
    el.dataset.estado = s.estado || "local";
    el.addEventListener("dblclick", (e) => {
      if (e.target.closest("button, input, label")) return;
      if (s.estado === "local") openInEditor(s.id);
      else if (s.estado === "web") fetchFromWeb(s).catch((err) => notify(err.message, "mal"));
    });
    draggable(el, "sistema", s.id);
    if (inManualOrder) {
      droppable(el, (a) => a.tipo === "sistema" && !idsOf(a).includes(s.id), (a) => move(idsOf(a), s.carpeta || null, s.id));
    }
    return el;
  }

  return { card };
}

// Spanish alias (1.x compatibility): still imported by an unmigrated view.
export { createSystemCard as crearTarjetaSistema };
