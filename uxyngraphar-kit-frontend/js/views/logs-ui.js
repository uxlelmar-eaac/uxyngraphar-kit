// Shared pieces of the Logs viewer (Creator drawer and global section).

import { h, clear, button, notify } from "../ui.js";
import {
  list, clear as clearLog, subscribe, exportText, errorCount,
  mergeServer,
} from "../log.js";
import { get } from "../api.js";
import { getLocale, t } from "../i18n/index.js";

function timeOf(iso) {
  try {
    return new Date(iso).toLocaleTimeString(getLocale(), { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return iso || "";
  }
}

function row(e) {
  return h("article", { class: `log-fila log-${e.nivel}`, "data-origen": e.origen },
    h("div", { class: "log-meta" },
      h("span", { class: "log-hora", text: timeOf(e.t) }),
      h("span", { class: "log-origen", text: e.origen }),
      e.ms != null ? h("span", { class: "tenue", text: `${e.ms} ms` }) : null,
      e.ok === false ? h("span", { class: "log-bad", text: t("logs.failed") }) : null),
    h("p", { class: "log-titulo", text: e.titulo }),
    e.detalle ? h("p", { class: "tenue log-detalle", text: e.detalle }) : null,
    e.datos !== undefined
      ? h("details", { class: "log-datos" },
          h("summary", { text: t("logs.data") }),
          h("pre", { text: (() => { try { return JSON.stringify(e.datos, null, 2); } catch { return String(e.datos); } })() }))
      : null);
}

/**
 * Reusable logs panel. Returns { node, refresh, open, destroy }.
 * `collapsible`: when true it starts closed (drawer).
 */
export function logsPanel({ collapsible = false, title = t("logs.title"), withSource = false } = {}) {
  let level = "";
  let source = "";
  let open = !collapsible;
  const listEl = h("div", { class: "log-lista", role: "log", "aria-live": "polite" });
  const badge = h("span", { class: "insignia nota log-badge", hidden: true, text: "0" });
  const body = h("div", { class: "log-cuerpo" }, listEl);
  const levelSelect = h("select", { "aria-label": t("logs.filter.level"), class: "breve" },
    h("option", { value: "", text: t("logs.level.all") }),
    h("option", { value: "error", text: t("logs.level.errors") }),
    h("option", { value: "aviso", text: t("logs.level.warnings") }),
    h("option", { value: "info", text: "Info" }));
  const sourceSelect = withSource
    ? h("select", { "aria-label": t("logs.filter.origin"), class: "breve" },
        h("option", { value: "", text: t("logs.origin.all") }),
        ["api", "agente", "creador", "panel", "sistema"].map((o) => h("option", { value: o, text: o })))
    : null;

  function renderList() {
    const items = list({ nivel: level || undefined, origen: source || undefined });
    clear(listEl, items.length
      ? items.map(row)
      : h("p", { class: "tenue", text: t("logs.empty") }));
    const n = errorCount();
    badge.textContent = String(n);
    badge.hidden = n === 0;
  }

  async function fetchServer() {
    try {
      const r = await get("/api/logs", {});
      mergeServer(Array.isArray(r) ? r : []);
    } catch { /* no endpoint or no session */ }
  }

  levelSelect.addEventListener("change", () => { level = levelSelect.value; renderList(); });
  if (sourceSelect) sourceSelect.addEventListener("change", () => { source = sourceSelect.value; renderList(); });

  const bar = h("div", { class: "fila log-barra" },
    levelSelect,
    sourceSelect,
    h("span", { class: "espacio" }),
    button(t("logs.copy"), async () => {
      try {
        await navigator.clipboard.writeText(exportText({
          nivel: level || undefined,
          origen: source || undefined,
        }));
        notify(t("logs.copied"));
      } catch {
        notify(t("logs.copy_failed"), "mal");
      }
    }, { class: "pequeno" }),
    button(t("logs.clear"), () => { clearLog(); renderList(); }, { class: "pequeno" }),
    button(t("logs.refresh"), async () => { await fetchServer(); renderList(); }, { class: "pequeno" }));

  const head = collapsible
    ? h("button", { type: "button", class: "log-toggle", "aria-expanded": "false" },
        h("span", { text: title }), badge, h("span", { class: "tenue", text: t("logs.toggle_hint") }))
    : h("div", { class: "fila separada" }, h("h2", { text: title }), badge);

  if (collapsible) {
    body.hidden = true;
    bar.hidden = true;
    head.addEventListener("click", () => {
      open = !open;
      body.hidden = !open;
      bar.hidden = !open;
      head.setAttribute("aria-expanded", String(open));
      if (open) void fetchServer().then(renderList);
    });
  }

  const node = h("section", { class: "logs-panel" + (collapsible ? " logs-cajon" : ""), "aria-label": title },
    head, collapsible ? null : bar, body, collapsible ? bar : null);

  const unsubscribe = subscribe(() => {
    renderList();
    if (collapsible && !open && errorCount() > 0) {
      open = true;
      body.hidden = false;
      bar.hidden = false;
      head.setAttribute("aria-expanded", "true");
    }
  });
  renderList();
  void fetchServer().then(renderList);

  return {
    node,
    refresh: async () => { await fetchServer(); renderList(); },
    open: () => {
      if (!collapsible) return;
      open = true;
      body.hidden = false;
      bar.hidden = false;
      head.setAttribute("aria-expanded", "true");
      void fetchServer().then(renderList);
    },
    destroy: () => unsubscribe(),
  };
}
