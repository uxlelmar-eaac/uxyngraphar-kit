// Web draft sync: pull a draft to this device or push local changes, with web-vs-device conflict cards.

import { obtener, enviar } from "../api.js";
import { h, clear, button, badge, notify } from "../ui.js";
import { record } from "../log.js";
import { t } from "../i18n/index.js";

export function conflicto(r, alElegir) {
  return h("div", { class: "pila" },
    h("div", { class: "banda aviso", text: t("csync.conflict_banner", { slug: r.slug, rev: r.revision_web }) }),
    r.diferencias.map((d) => h("details", {}, h("summary", { text: `${d.ruta} (${d.cambio})` }), h("pre", { class: "diferencias", text: d.diff }))),
    h("div", { class: "fila" }, button(t("csync.keep_web"), () => alElegir("web"), { class: "pequeno" }),
      button(t("csync.keep_local"), () => alElegir("local"), { class: "pequeno" })));
}

export async function sincronizarBorrador(accion, slug, zona, alTerminar, conservar) {
  const r = await enviar(`/api/creador/${accion}`, { slug, ...(conservar ? { conservar } : {}) });
  if (r.conflicto) {
    clear(zona, conflicto(r, (c) => sincronizarBorrador(accion, slug, zona, alTerminar, c)));
    return;
  }
  clear(zona);
  notify(accion === "subir" ? t("csync.pushed", { slug: slug }) : r.accion === "al_dia" ? t("csync.up_to_date", { slug: slug }) : t("csync.pulled", { slug: slug }));
  if (alTerminar) await alTerminar(r);
}

// `tarjetaCreador`: legacy Spanish name still imported by unmigrated views.
export async function tarjetaCreador({ alTraer } = {}) {
  const zona = h("div", { class: "pila" });
  const detalle = h("div", { class: "pila" });

  async function render() {
    const cuenta = await obtener("/api/account");
    if (!cuenta || cuenta.tipo !== "sesion") {
      clear(zona, h("p", { class: "tenue", text: t("csync.sign_in") }));
      return;
    }
    let filas = [];
    try {
      filas = await obtener("/api/creator/drafts");
    } catch (e) {
      clear(zona, h("div", { class: "banda aviso", text: t("csync.query_failed", { error: e.message || e }) }));
      return;
    }
    clear(zona,
      h("p", { class: "tenue", text: t("csync.hint") }),
      filas.length ? h("ul", { class: "lista" }, filas.map((f) => h("li", { class: "fila separada" },
        h("span", {}, h("b", { text: f.titulo || f.slug }), h("span", { class: "tenue", text: ` ${f.slug}` })),
        h("span", { class: "fila" },
          f.en_equipo ? badge(f.revision_equipo === f.revision ? t("csync.up_to_date_badge") : t("csync.here_badge"), "bien") : null,
          button(t("csync.bring"), () => sincronizarBorrador("bajar", f.slug, detalle, async (r) => { await render(); if (alTraer) await alTraer(r, f.slug); }), { class: "pequeno" }),
          f.en_equipo ? button(t("csync.push"), () => sincronizarBorrador("subir", f.slug, detalle, render), { class: "pequeno" }) : null))))
        : h("p", { class: "tenue", text: t("csync.no_drafts") }),
      detalle);
  }

  await render().catch((e) => clear(zona, h("div", { class: "banda aviso", text: String(e.message || e) })));
  return h("div", { class: "pila" }, h("h3", { text: t("csync.title") }), zona);
}
