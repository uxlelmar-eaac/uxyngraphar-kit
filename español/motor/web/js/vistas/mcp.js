// MCP: servidor de solo lectura del kit para agentes locales (herramientas, comando y registro a mano).

import { obtener, nombreDe } from "../api.js";
import { h, cabecera, boton, insignia, avisar } from "../ui.js";

export async function vista(_params, { ir }) {
  const datos = await obtener("/api/mcp");
  const manual = JSON.stringify({ mcpServers: { uxyngraphar: datos.mcp_manual } }, null, 2);
  const conMcp = (datos.agentes || []).filter((a) => a.mcp);
  const sinMcp = (datos.agentes || []).filter((a) => !a.mcp);
  const vinculados = conMcp.filter((a) => (a.proyectos || []).length > 0);

  async function copiar(texto, aviso = "Copiado") {
    await navigator.clipboard.writeText(texto);
    avisar(aviso);
  }

  const filaHerramienta = (t) => h("li", { class: "mcp-herramienta" },
    h("div", { class: "mcp-herramienta-cabeza" },
      h("code", { class: "mcp-herramienta-nombre", texto: t.nombre }),
      t.requeridos?.length
        ? insignia(t.requeridos.join(", "))
        : insignia("sin args")),
    h("p", { class: "mcp-herramienta-desc", texto: t.descripcion }),
    t.parametros?.length
      ? h("p", { class: "tenue mcp-herramienta-params", texto: `Parámetros: ${t.parametros.join(", ")}` })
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
    cabecera("MCP", "Servidor de solo lectura para tus agentes locales.",
      boton("Ir a Agentes", () => ir("agentes"), { clase: "pequeno", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro",
      texto: "uxyngraphar se registra como servidor MCP (stdio). Solo lectura y consulta de núcleo: no instala, no quita ni cambia el flujo." }),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: "Arranque" }),
        insignia(datos.solo_lectura ? "solo lectura" : "lectura/escritura", "bien")),
      h("p", { class: "tenue",
        texto: `Protocolo ${datos.protocolo}. Los agentes lo arrancan al conectar un proyecto; también puedes lanzarlo a mano desde la carpeta del proyecto.` }),
      h("div", { class: "mcp-comando" },
        h("code", { texto: datos.comando || "uxyngraphar mcp" }),
        boton("Copiar", () => copiar(datos.comando || "uxyngraphar mcp", "Comando copiado"), { clase: "pequeno fantasma", icono: "copiar" })),
      vinculados.length
        ? h("p", { class: "tenue",
          texto: `${vinculados.length} agente${vinculados.length === 1 ? "" : "s"} ya lo usan en algún proyecto.` })
        : h("p", { class: "tenue", texto: "Ningún agente lo tiene vinculado aún. Conéctalo desde Agentes." })),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: "Herramientas" }),
        h("span", { class: "agentes-grupo-cuenta", texto: String((datos.herramientas || []).length) })),
      h("p", { class: "tenue",
        texto: "Lo que el agente puede llamar. leer_sistema y permisos_del_sistema exigen integridad; si un sistema está alterado, el MCP responde con error." }),
      h("ul", { class: "lista mcp-herramientas" }, ...(datos.herramientas || []).map(filaHerramienta))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("h2", { texto: "Configurar a mano" }),
      h("p", { class: "tenue",
        texto: "Para Grok u otro cliente sin conector automático: pega esta entrada en su configuración MCP." }),
      h("pre", { class: "informe mcp-manual", texto: manual }),
      h("div", { class: "fila" },
        boton("Copiar JSON", () => copiar(manual, "Configuración copiada"), { clase: "pequeno", icono: "copiar" }))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: "Agentes" }),
        boton("Gestionar vínculos", () => ir("agentes"), { clase: "pequeno fantasma" })),
      h("p", { class: "tenue",
        texto: "Al conectar desde Agentes se escribe el bloque de instrucciones y, si el cliente lo admite, la entrada MCP." }),
      conMcp.length
        ? h("ul", { class: "lista" }, ...conMcp.map(filaAgente))
        : null,
      sinMcp.length
        ? h("div", { class: "mcp-sin-auto" },
          h("h3", { texto: "Sin MCP automático" }),
          h("ul", { class: "lista" }, ...sinMcp.map(filaAgente)))
        : null));
}
