// AI subscriptions (CLI on the device + keys on the web). Lives in Account; moved out of Agents (1.7.2 workspace).

import { get, post } from "../api.js";
import { h, clear, button, badge, notify, dialog } from "../ui.js";
import { t } from "../i18n/index.js";

function openUrl(url) {
  if (url) window.open(url, "_blank", "noopener,noreferrer");
}

async function startCliLogin(s) {
  let state;
  try {
    state = await post("/api/ai/subscriptions/start", { proveedor: s.proveedor });
  } catch (e) {
    notify(e?.message || t("ai.login_failed", { name: s.nombre }), "mal");
    return;
  }
  const box = h("div", { class: "pila" });
  let alive = true;
  let timer = null;

  function render(est) {
    const nodes = [];
    if (est.estado === "listo") {
      nodes.push(h("div", { class: "banda acento", style: "display:block" },
        h("strong", { text: t("ai.ready") }), t("ai.ready_hint", { name: s.nombre })));
    } else if (est.estado === "error") {
      nodes.push(h("div", { class: "banda aviso", style: "display:block" },
        h("strong", { text: t("ai.login_incomplete") }),
        est.error || t("ai.login_hint_cmd", { cmd: s.iniciar_sesion })));
    } else {
      nodes.push(h("p", { class: "tenue", text: est.url
        ? t("ai.provider_page")
        : t("ai.waiting_link", { name: s.nombre }) }));
    }
    if (est.codigo) {
      nodes.push(h("div", { class: "banda acento fila separada" },
        h("span", {}, t("ai.code"), h("strong", { style: "font-size:1.15em;letter-spacing:0.08em", text: est.codigo })),
        button(t("ai.copy_code"), async () => { await navigator.clipboard.writeText(est.codigo); notify(t("ai.code_copied")); }, { class: "pequeno" })));
    }
    if (est.url) {
      nodes.push(h("div", { class: "acciones" },
        button(t("ai.open_login"), () => openUrl(est.url), { class: "primario pequeno" }),
        button(t("ai.copy_link"), async () => { await navigator.clipboard.writeText(est.url); notify(t("ai.link_copied")); }, { class: "pequeno" })));
    }
    if (est.salida?.length) {
      nodes.push(h("pre", { class: "informe", text: est.salida.join("\n") }));
    }
    clear(box, nodes);
  }

  render(state);
  if (state.estado === "listo") notify(t("ai.logged_in", { name: s.nombre }), "bien");

  const poll = async () => {
    if (!alive || state.estado !== "en_curso") return;
    try {
      state = await get(`/api/ai/subscriptions/status?id=${encodeURIComponent(state.id)}`);
      if (!alive) return;
      render(state);
      if (state.estado === "listo") {
        notify(t("ai.logged_in", { name: s.nombre }), "bien");
        return;
      }
      if (state.estado === "en_curso") timer = setTimeout(poll, 1200);
    } catch {
      if (alive) timer = setTimeout(poll, 2000);
    }
  };
  if (state.estado === "en_curso") timer = setTimeout(poll, 1000);

  await dialog({
    title: t("ai.login_title", { name: s.nombre }),
    content: box,
    cancel: t("common.close"),
    actions: s.url_claves ? [{ text: t("ai.open_keys"), class: "pequeno", action: () => { openUrl(s.url_claves); return false; } }] : [],
  });
  alive = false;
  if (timer) clearTimeout(timer);
  if (state.estado === "en_curso") {
    post("/api/ai/subscriptions/cancel", { id: state.id }).catch(() => {});
  }
}

/** Full subscriptions block (CLI + web). Null if the API does not answer. */
export async function subscriptionsSection() {
  const subs = await get("/api/ai/subscriptions").catch(() => null);
  if (!subs) return null;

  const subCard = (s) => h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("h3", { text: s.nombre }),
      h("div", { class: "fila" },
        badge(t("ai.risk", { risk: s.riesgo }), s.riesgo === "bajo" ? "bien" : "nota"),
        s.instalada ? badge(t("ai.on_device"), "bien") : badge(t("ai.not_installed")))),
    h("p", { class: "tenue", text: s.planes }),
    h("div", { class: s.riesgo === "bajo" ? "banda acento" : "banda aviso", style: "display:block" },
      h("strong", { text: s.riesgo === "bajo" ? t("ai.how") : t("ai.how_warn") }), s.aviso),
    h("p", { class: "tenue", text: t("ai.session_cmd", { cmd: s.iniciar_sesion }) }),
    h("div", { class: "acciones" },
      s.instalada
        ? button(t("tool.account.sign_in"), () => startCliLogin(s), { class: "primario pequeno" })
        : (s.url_instalar ? button(t("ai.install_cli"), () => openUrl(s.url_instalar), { class: "primario pequeno" }) : null),
      s.url_claves ? button(t("ai.open_key_web"), () => openUrl(s.url_claves), { class: "pequeno" }) : null,
      button(t("ai.copy_command"), async () => { await navigator.clipboard.writeText(s.iniciar_sesion.split("  ")[0]); notify(t("mcp.copied")); }, { class: "pequeno fantasma" })));

  const webCard = (w) => h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("h3", { text: w.nombre }),
      badge(t("ai.risk", { risk: w.riesgo }), w.riesgo === "bajo" ? "bien" : "nota")),
    h("p", { class: "tenue", text: w.planes }),
    h("div", { class: w.riesgo === "bajo" ? "banda acento" : "banda aviso", style: "display:block" },
      h("strong", { text: t("ai.how") }), w.aviso),
    h("div", { class: "acciones" },
      button(t("ai.open_key_web"), () => openUrl(w.url_claves), { class: "primario pequeno" }),
      subs.url_cuenta_ia ? button(t("ai.paste_account"), () => openUrl(subs.url_cuenta_ia), { class: "pequeno" }) : null));

  return h("div", { class: "pila seccion" },
    h("h2", { text: t("ai.title") }),
    h("p", { class: "tenue", text: t("ai.intro") }),
    h("div", { class: "rejilla" }, subs.disponibles.map(subCard)),
    subs.web?.length ? h("h3", { text: t("ai.web_title") }) : null,
    subs.web?.length ? h("div", { class: "rejilla" }, subs.web.map(webCard)) : null,
    ...(subs.no_permitidas || []).map((n) => h("div", { class: "banda aviso", style: "display:block" },
      h("strong", { text: t("ai.unavailable", { name: n.nombre }) }), n.motivo)),
    h("p", { class: "tenue", text: t("ai.reviewed", { date: subs.revisado }) }));
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { subscriptionsSection as seccionSuscripciones };
