// MCP: kit server (read, core query and confirmed write).

import { get, baseName } from "../api.js";
import { h, header, button, badge, notify } from "../ui.js";
import { t } from "../i18n/index.js";

const LAYER_ORDER = ["lectura", "consulta_nucleo", "escritura"];
const layerLabel = (layer) => ({
  lectura: t("mcp.layer.read"),
  consulta_nucleo: t("mcp.layer.core_query"),
  escritura: t("mcp.layer.write"),
}[layer] || layer || t("mcp.layer.read"));

export async function vista(_params, { ir: go }) {
  const data = await get("/api/mcp");
  const manual = JSON.stringify({ mcpServers: { uxyngraphar: data.mcp_manual } }, null, 2);
  const withMcp = (data.agentes || []).filter((a) => a.mcp);
  const withoutMcp = (data.agentes || []).filter((a) => !a.mcp);
  const linked = withMcp.filter((a) => (a.proyectos || []).length > 0);
  const byLayer = {};
  for (const tool of data.herramientas || []) {
    const c = tool.capa || "lectura";
    (byLayer[c] || (byLayer[c] = [])).push(tool);
  }

  async function copy(text, message = t("mcp.copied")) {
    await navigator.clipboard.writeText(text);
    notify(message);
  }

  const toolRow = (item) => h("li", { class: "mcp-herramienta" },
    h("div", { class: "mcp-herramienta-cabeza" },
      h("code", { class: "mcp-herramienta-nombre", text: item.nombre }),
      badge(layerLabel(item.capa), item.capa === "escritura" ? "aviso" : (item.capa === "consulta_nucleo" ? "acento" : "")),
      item.requeridos?.length ? badge(item.requeridos.join(", ")) : badge(t("mcp.no_args"))),
    h("p", { class: "mcp-herramienta-desc", text: item.descripcion }),
    item.parametros?.length
      ? h("p", { class: "tenue mcp-herramienta-params", text: t("mcp.params", { params: item.parametros.join(", ") }) })
      : null);

  const agentRow = (a) => {
    const n = (a.proyectos || []).length;
    const detail = n
      ? a.proyectos.map(baseName).join(", ")
      : (a.detectado ? t("mcp.detected_unlinked") : t("mcp.not_on_device"));
    return h("li", {},
      h("div", { class: "mcp-agente-fila" },
        h("strong", { text: a.nombre }),
        a.mcp ? badge("MCP", "bien") : badge(t("mcp.badge_manual"), "aviso"),
        n ? badge(t("mcp.projects_count", { count: n }), "acento") : null),
      h("p", { class: "tenue", text: detail }));
  };

  return h("div", { class: "mcp-pagina" },
    header("MCP", t("mcp.subtitle"),
      button(t("nav.connect"), () => go("connect"), { class: "pequeno", icono: "conectar" }),
      button(t("nav.agents"), () => go("agents"), { class: "pequeno fantasma", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro", text: t("mcp.intro") }),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { text: t("mcp.startup") }),
        data.escritura_confirmada ? badge(t("mcp.write_confirmed"), "aviso") : badge(t("mcp.read_only"), "bien")),
      h("p", { class: "tenue",
        text: t("mcp.protocol_line", { protocol: data.protocolo, layers: (data.capas || []).join(", ") || t("mcp.layers_default") }) }),
      h("div", { class: "mcp-comando" },
        h("code", { text: data.comando || "uxyngraphar mcp" }),
        button(t("mcp.copy"), () => copy(data.comando || "uxyngraphar mcp", t("mcp.command_copied")), { class: "pequeno fantasma", icono: "copiar" })),
      linked.length
        ? h("p", { class: "tenue", text: t("mcp.linked_count", { count: linked.length }) })
        : h("p", { class: "tenue", text: t("mcp.no_agents_linked") })),
    ...LAYER_ORDER.filter((c) => byLayer[c]?.length).map((layer) =>
      h("section", { class: "tarjeta pila mcp-bloque" },
        h("header", { class: "mcp-bloque-cabeza" },
          h("h2", { text: layerLabel(layer) }),
          h("span", { class: "agentes-grupo-cuenta", text: String(byLayer[layer].length) })),
        layer === "escritura"
          ? h("p", { class: "tenue", text: t("mcp.write_flow") })
          : null,
        h("ul", { class: "lista mcp-herramientas" }, ...byLayer[layer].map(toolRow)))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("h2", { text: t("mcp.manual_title") }),
      h("p", { class: "tenue", text: t("mcp.manual_hint") }),
      h("pre", { class: "informe mcp-manual", text: manual }),
      h("div", { class: "fila" },
        button(t("mcp.manual_copy"), () => copy(manual, t("mcp.config_copied")), { class: "pequeno", icono: "copiar" }),
        button(t("mcp.open_connect"), () => go("connect"), { class: "pequeno fantasma", icono: "conectar" }))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { text: t("mcp.agents_title") }),
        button(t("mcp.manage_links"), () => go("agentes"), { class: "pequeno fantasma" })),
      withMcp.length ? h("ul", { class: "lista" }, ...withMcp.map(agentRow)) : null,
      withoutMcp.length
        ? h("div", { class: "mcp-sin-auto" },
          h("h3", { text: t("mcp.no_auto_title") }),
          h("ul", { class: "lista" }, ...withoutMcp.map(agentRow)))
        : null));
}
