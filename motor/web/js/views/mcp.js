// MCP: servidor del kit (lectura, núcleo y escritura confirmada).

import { obtener, nombreDe } from "../api.js";
import { h, cabecera, boton, insignia, avisar } from "../ui.js";
import { t } from "../i18n/index.js";

const CAPA_ORDEN = ["lectura", "consulta_nucleo", "escritura"];
const layerLabel = (capa) => ({
  lectura: t("mcp.layer.read"),
  consulta_nucleo: t("mcp.layer.core_query"),
  escritura: t("mcp.layer.write"),
}[capa] || capa || t("mcp.layer.read"));

export async function vista(_params, { ir }) {
  const datos = await obtener("/api/mcp");
  const manual = JSON.stringify({ mcpServers: { uxyngraphar: datos.mcp_manual } }, null, 2);
  const conMcp = (datos.agentes || []).filter((a) => a.mcp);
  const sinMcp = (datos.agentes || []).filter((a) => !a.mcp);
  const vinculados = conMcp.filter((a) => (a.proyectos || []).length > 0);
  const porCapa = {};
  for (const t of datos.herramientas || []) {
    const c = t.capa || "lectura";
    (porCapa[c] || (porCapa[c] = [])).push(t);
  }

  async function copiar(texto, aviso = t("mcp.copied")) {
    await navigator.clipboard.writeText(texto);
    avisar(aviso);
  }

  const filaHerramienta = (item) => h("li", { class: "mcp-herramienta" },
    h("div", { class: "mcp-herramienta-cabeza" },
      h("code", { class: "mcp-herramienta-nombre", texto: item.nombre }),
      insignia(layerLabel(item.capa), item.capa === "escritura" ? "aviso" : (item.capa === "consulta_nucleo" ? "acento" : "")),
      item.requeridos?.length ? insignia(item.requeridos.join(", ")) : insignia(t("mcp.no_args"))),
    h("p", { class: "mcp-herramienta-desc", texto: item.descripcion }),
    item.parametros?.length
      ? h("p", { class: "tenue mcp-herramienta-params", texto: t("mcp.params", { params: item.parametros.join(", ") }) })
      : null);

  const filaAgente = (a) => {
    const n = (a.proyectos || []).length;
    const detalle = n
      ? a.proyectos.map(nombreDe).join(", ")
      : (a.detectado ? "Detectado · sin vincular" : "No está en este equipo");
    return h("li", {},
      h("div", { class: "mcp-agente-fila" },
        h("strong", { texto: a.nombre }),
        a.mcp ? insignia("MCP", "bien") : insignia("manual", "aviso"),
        n ? insignia(`${n} proyecto${n === 1 ? "" : "s"}`, "acento") : null),
      h("p", { class: "tenue", texto: detalle }));
  };

  return h("div", { class: "mcp-pagina" },
    cabecera("MCP", t("mcp.subtitle"),
      boton(t("nav.connect"), () => ir("connect"), { clase: "pequeno", icono: "conectar" }),
      boton(t("nav.agents"), () => ir("agents"), { clase: "pequeno fantasma", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro", texto: t("mcp.intro") }),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: t("mcp.startup") }),
        datos.escritura_confirmada ? insignia(t("mcp.write_confirmed"), "aviso") : insignia(t("mcp.read_only"), "bien")),
      h("p", { class: "tenue",
        texto: `Protocolo ${datos.protocolo}. Capas: ${(datos.capas || []).join(", ") || "lectura"}.` }),
      h("div", { class: "mcp-comando" },
        h("code", { texto: datos.comando || "uxyngraphar mcp" }),
        boton(t("mcp.copy"), () => copiar(datos.comando || "uxyngraphar mcp", t("mcp.command_copied")), { clase: "pequeno fantasma", icono: "copiar" })),
      vinculados.length
        ? h("p", { class: "tenue",
          texto: `${vinculados.length} agente${vinculados.length === 1 ? "" : "s"} ya lo usan en algún proyecto.` })
        : h("p", { class: "tenue", texto: t("mcp.no_agents_linked") })),
    ...CAPA_ORDEN.filter((c) => porCapa[c]?.length).map((capa) =>
      h("section", { class: "tarjeta pila mcp-bloque" },
        h("header", { class: "mcp-bloque-cabeza" },
          h("h2", { texto: layerLabel(capa) }),
          h("span", { class: "agentes-grupo-cuenta", texto: String(porCapa[capa].length) })),
        capa === "escritura"
          ? h("p", { class: "tenue",
            texto: "Primera llamada sin confirmación → JSON con requiere_confirmacion. La persona aprueba la frase; el agente rellama." })
          : null,
        h("ul", { class: "lista mcp-herramientas" }, ...porCapa[capa].map(filaHerramienta)))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("h2", { texto: t("mcp.manual_title") }),
      h("p", { class: "tenue",
        texto: "Para Grok u otro cliente sin conector automático. Mejor: sección Conectar con prompt humano." }),
      h("pre", { class: "informe mcp-manual", texto: manual }),
      h("div", { class: "fila" },
        boton(t("mcp.manual_copy"), () => copiar(manual, t("mcp.config_copied")), { clase: "pequeno", icono: "copiar" }),
        boton(t("mcp.open_connect"), () => ir("connect"), { clase: "pequeno fantasma", icono: "conectar" }))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: "Agentes" }),
        boton("Gestionar vínculos", () => ir("agentes"), { clase: "pequeno fantasma" })),
      conMcp.length ? h("ul", { class: "lista" }, ...conMcp.map(filaAgente)) : null,
      sinMcp.length
        ? h("div", { class: "mcp-sin-auto" },
          h("h3", { texto: "Sin MCP automático" }),
          h("ul", { class: "lista" }, ...sinMcp.map(filaAgente)))
        : null));
}
