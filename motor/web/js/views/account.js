// Account: local kit settings on direct tabs (Tool and session, GitHub, Web sync, Logs).

import { h, clear, icon } from "../ui.js";
import { t } from "../i18n/index.js";
import { vista as toolView } from "./tool.js";           // tool.js: migrated in a later batch
import { seccionGithub as githubSection } from "./github.js"; // github.js: migrated in a later batch
import { tarjetaCreador as creatorCard } from "./creator.js"; // creator.js: migrated in a later batch
import { logsPanel } from "./logs-ui.js";

const TABS = [
  ["herramienta", "account.tab.tool", "herramienta"],
  ["github", "account.tab.github", "subir"],
  ["borradores", "account.tab.sync", "descargar"],
  ["logs", "account.tab.logs", "lista"],
];

export async function vista(params, { ir: go }) {
  const active = TABS.some(([id]) => id === params.pestana) ? params.pestana : "herramienta";

  const bar = h("div", { class: "cuenta-pestanas", role: "tablist", "aria-label": t("account.aria") },
    ...TABS.map(([id, labelKey, ic]) => h("button", {
      type: "button",
      role: "tab",
      class: "cuenta-tab",
      "aria-selected": String(active === id),
      onclick: () => go("cuenta", id === "herramienta" ? undefined : { pestana: id }),
    }, icon(ic), h("span", { text: t(labelKey) }))));

  const body = h("div", { class: "cuenta-cuerpo" });

  if (active === "herramienta") {
    const node = await toolView().catch((e) => h("div", { class: "banda mal", text: e.message || String(e) }));
    clear(body, node);
  } else if (active === "github") {
    const node = await githubSection({ recargar: () => go("cuenta", { pestana: "github" }) })
      .catch((e) => h("div", { class: "banda mal", text: `GitHub: ${e.message}` }));
    clear(body, node);
  } else if (active === "borradores") {
    const node = await creatorCard({ alTraer: async (r, slug) => go("editor", { sistema: r?.slug || r?.id || slug }) })
      .catch((e) => h("div", { class: "banda mal", text: e.message || String(e) }));
    clear(body, node);
  } else if (active === "logs") {
    const logs = logsPanel({ collapsible: false, title: t("account.logs_title") });
    clear(body, logs.node);
  }

  return h("div", { class: "cuenta-vista" }, bar, body);
}
