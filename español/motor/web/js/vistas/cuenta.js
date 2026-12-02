// Cuenta: sesión, herramienta, GitHub, suscripciones IA, borradores y logs.

import { h, cabecera, boton, icono } from "../ui.js";
import { panelLogs } from "./logs-ui.js";
import { tarjetaCreador } from "./creador.js";
import { seccionGithub } from "./github.js";
import { seccionSuscripciones } from "./suscripciones-ia.js";

function tarjetaCuenta(titulo, iconoNombre, texto, accion) {
  return h("div", { class: "tarjeta tarjeta-item tarjeta-acceso" },
    h("div", { class: "tarjeta-acceso-cabeza" }, h("span", { class: "tarjeta-icono" }, icono(iconoNombre)), h("h3", { texto: titulo })),
    h("p", { class: "tenue", texto }),
    h("div", { class: "acciones" }, boton("Abrir", accion, { clase: "pequeno", icono: "flecha" })));
}

export async function vista(params, { ir, recargar }) {
  const pestana = params.pestana || "inicio";

  if (pestana === "logs") {
    const logs = panelLogs({ colapsable: false, titulo: "Logs del panel" });
    return h("div", {},
      cabecera("Logs", "Registro del panel (API, sync). Los agentes locales usan MCP, no el chat del kit.",
        boton("Volver a Cuenta", () => ir("cuenta"), { clase: "pequeno fantasma" })),
      logs.nodo);
  }

  if (pestana === "borradores") {
    return h("div", {},
      cabecera("Borradores en la web", "Puente web ↔ este equipo.",
        boton("Volver a Cuenta", () => ir("cuenta"), { clase: "pequeno fantasma" })),
      await tarjetaCreador({ alTraer: async (r, slug) => ir("conexiones", { sistema: r?.slug || r?.id || slug }) }));
  }

  if (pestana === "github") {
    const github = await seccionGithub({ recargar: () => ir("cuenta", { pestana: "github" }) })
      .catch((e) => h("div", { class: "banda mal", texto: `GitHub: ${e.message}` }));
    return h("div", {},
      cabecera("GitHub", "Respaldo de sistemas y flujos.",
        boton("Volver a Cuenta", () => ir("cuenta"), { clase: "pequeno fantasma" })),
      github);
  }

  if (pestana === "suscripciones") {
    const subs = await seccionSuscripciones();
    return h("div", {},
      cabecera("Suscripciones de IA", "CLI en el equipo y claves en la cuenta web.",
        boton("Volver a Cuenta", () => ir("cuenta"), { clase: "pequeno fantasma" })),
      subs || h("p", { class: "tenue", texto: "No se pudo cargar el listado de suscripciones." }));
  }

  return h("div", {},
    cabecera("Cuenta", "Sesión, respaldos, suscripciones y registro. Los agentes locales están en Agentes."),
    h("div", { class: "rejilla" },
      tarjetaCuenta("Herramienta y sesión", "herramienta", "Versión, actualizar, reparar y cerrar sesión.", () => ir("herramienta")),
      tarjetaCuenta("Agentes", "conexiones", "Editor en vivo del sistema y vínculos con Claude, Cursor, Codex…", () => ir("conexiones")),
      tarjetaCuenta("GitHub", "subir", "Respaldo automático de sistemas y flujos.", () => ir("cuenta", { pestana: "github" })),
      tarjetaCuenta("Suscripciones de IA", "creador", "CLI oficiales y claves en la cuenta web.", () => ir("cuenta", { pestana: "suscripciones" })),
      tarjetaCuenta("Borradores web", "subir", "Traer o subir borradores sincronizados con la cuenta.", () => ir("cuenta", { pestana: "borradores" })),
      tarjetaCuenta("Logs", "lista", "Eventos del panel y errores.", () => ir("cuenta", { pestana: "logs" }))));
}
