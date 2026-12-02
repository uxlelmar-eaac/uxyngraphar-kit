// Cuenta: hub de sesión, herramienta y logs (1.7.0: Agentes es sección propia del menú).

import { h, cabecera, boton, icono } from "../ui.js";
import { panelLogs } from "./logs-ui.js";
import { tarjetaCreador } from "./creador.js";

function tarjetaCuenta(titulo, iconoNombre, texto, accion) {
  return h("div", { class: "tarjeta tarjeta-item tarjeta-acceso" },
    h("div", { class: "tarjeta-acceso-cabeza" }, h("span", { class: "tarjeta-icono" }, icono(iconoNombre)), h("h3", { texto: titulo })),
    h("p", { class: "tenue", texto }),
    h("div", { class: "acciones" }, boton("Abrir", accion, { clase: "pequeno", icono: "flecha" })));
}

export async function vista(params, { ir }) {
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
      await tarjetaCreador({ alTraer: async (r, slug) => ir("creador", { id: r?.slug || r?.id || slug }) }));
  }

  return h("div", {},
    cabecera("Cuenta", "Sesión, herramienta, borradores web y registro. Los agentes locales están en Agentes."),
    h("div", { class: "rejilla" },
      tarjetaCuenta("Herramienta y sesión", "herramienta", "Versión, actualizar, reparar y cerrar sesión.", () => ir("herramienta")),
      tarjetaCuenta("Agentes", "conexiones", "Conectar Claude, Cursor, Codex… y MCP.", () => ir("conexiones")),
      tarjetaCuenta("Borradores web", "subir", "Traer o subir borradores sincronizados con la cuenta.", () => ir("cuenta", { pestana: "borradores" })),
      tarjetaCuenta("Logs", "lista", "Eventos del panel y errores.", () => ir("cuenta", { pestana: "logs" }))));
}
