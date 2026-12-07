// Compact project card (Home) and status utilities.

import { h, button, badge } from "../ui.js";
import { MODOS } from "../flow.js";
import { t } from "../i18n/index.js";

const systemsDetail = (p) => [p.sistemas.length ? t("tool.library.count", { count: p.sistemas.length }) : t("projects.no_systems"),
  p.modo ? ` \u00B7 ${MODOS[p.modo]?.titulo || p.modo}` : ""];

export function projectStatus(p) {
  if (!p.existe) return badge(t("projects.badge.folder_missing"), "mal");
  if (p.alterados) return badge(t("projects.badge.altered", { count: p.alterados }), "mal");
  if (p.actualizables) return badge(t("projects.badge.updates", { count: p.actualizables }), "aviso");
  if (!p.sistemas.length) return badge(t("projects.badge.no_systems"));
  return badge(t("projects.badge.up_to_date"), "bien");
}

// `tarjetaProyecto`: legacy Spanish name still imported by home.js until its next touch-up.
export function projectCard(p, go, onRemove) {
  const open = () => go("proyecto", { ruta: p.ruta });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("div", {}, h("h3", { text: p.nombre }), h("div", { class: "tenue", text: p.grupo })), projectStatus(p)),
    h("div", { class: "tenue" }, systemsDetail(p)),
    h("div", { class: "acciones" }, p.existe ? button(t("home.notice.open"), open, { class: "primario pequeno" }) : null,
      onRemove ? button(t("projects.remove_from_list"), onRemove, { class: "fantasma pequeno" }) : null));
}

export function monogram(name) {
  const noise = /^(cli|code|vs|code\)?|\(vs)$/i;
  const parts = String(name || "").trim().split(/[\s/]+/).filter(Boolean);
  const useful = parts.filter((p) => !noise.test(p.replace(/[()]/g, "")));
  const base = useful.length ? useful : parts;
  if (!base.length) return "?";
  if (base.length === 1) return base[0].slice(0, 2).toUpperCase();
  return (base[0][0] + base[1][0]).toUpperCase();
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { projectStatus as estadoProyecto, projectCard as tarjetaProyecto };
