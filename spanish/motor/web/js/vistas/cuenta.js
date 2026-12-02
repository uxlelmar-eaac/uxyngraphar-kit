// Cuenta: configuración del kit local en pestañas directas (Herramienta y sesión · GitHub · Sincronización web · Logs).

import { h, vaciar, icono } from "../ui.js";
import { vista as vistaHerramienta } from "./herramienta.js";
import { seccionGithub } from "./github.js";
import { tarjetaCreador } from "./creador.js";
import { panelLogs } from "./logs-ui.js";

const PESTANAS = [
  ["herramienta", "Herramienta y sesión", "herramienta"],
  ["github", "GitHub", "subir"],
  ["borradores", "Sincronización web", "descargar"],
  ["logs", "Logs", "lista"],
];

export async function vista(params, { ir }) {
  const valida = PESTANAS.some(([id]) => id === params.pestana) ? params.pestana : "herramienta";

  const barra = h("div", { class: "cuenta-pestanas", role: "tablist", "aria-label": "Ajustes de cuenta" },
    ...PESTANAS.map(([id, label, ic]) => h("button", {
      type: "button",
      role: "tab",
      class: "cuenta-tab",
      "aria-selected": String(valida === id),
      onclick: () => ir("cuenta", id === "herramienta" ? undefined : { pestana: id }),
    }, icono(ic), h("span", { texto: label }))));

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
    const logs = panelLogs({ colapsable: false, titulo: "Logs del panel" });
    vaciar(cuerpo, logs.nodo);
  }

  return h("div", { class: "cuenta-vista" }, barra, cuerpo);
}
