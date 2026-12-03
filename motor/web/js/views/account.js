// Cuenta: configuración del kit local en pestañas directas (Herramienta y sesión · GitHub · Sincronización web · Logs).

import { h, vaciar, icono } from "../ui.js";
import { t } from "../i18n/index.js";
import { vista as vistaHerramienta } from "./tool.js";
import { seccionGithub } from "./github.js";
import { tarjetaCreador } from "./creator.js";
import { panelLogs } from "./logs-ui.js";

const PESTANAS = [
  ["herramienta", "account.tab.tool", "herramienta"],
  ["github", "account.tab.github", "subir"],
  ["borradores", "account.tab.sync", "descargar"],
  ["logs", "account.tab.logs", "lista"],
];

export async function vista(params, { ir }) {
  const valida = PESTANAS.some(([id]) => id === params.pestana) ? params.pestana : "herramienta";

  const barra = h("div", { class: "cuenta-pestanas", role: "tablist", "aria-label": t("account.aria") },
    ...PESTANAS.map(([id, labelKey, ic]) => h("button", {
      type: "button",
      role: "tab",
      class: "cuenta-tab",
      "aria-selected": String(valida === id),
      onclick: () => ir("cuenta", id === "herramienta" ? undefined : { pestana: id }),
    }, icono(ic), h("span", { texto: t(labelKey) }))));

  const cuerpo = h("div", { class: "cuenta-cuerpo" });

  if (valida === "herramienta") {
    const nodo = await vistaHerramienta().catch((e) => h("div", { class: "banda mal", texto: e.message || String(e) }));
    vaciar(cuerpo, nodo);
  } else if (valida === "github") {
    const nodo = await seccionGithub({ recargar: () => ir("cuenta", { pestana: "github" }) })
      .catch((e) => h("div", { class: "banda mal", texto: `GitHub: ${e.message}` }));
    vaciar(cuerpo, nodo);
  } else if (valida === "borradores") {
    const nodo = await tarjetaCreador({ alTraer: async (r, slug) => ir("editor", { sistema: r?.slug || r?.id || slug }) })
      .catch((e) => h("div", { class: "banda mal", texto: e.message || String(e) }));
    vaciar(cuerpo, nodo);
  } else if (valida === "logs") {
    const logs = panelLogs({ colapsable: false, titulo: t("account.logs_title") });
    vaciar(cuerpo, logs.nodo);
  }

  return h("div", { class: "cuenta-vista" }, barra, cuerpo);
}
