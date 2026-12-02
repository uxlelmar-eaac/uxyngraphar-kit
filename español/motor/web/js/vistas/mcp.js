// MCP: servidor del kit (lectura, núcleo y escritura confirmada).

import { obtener, nombreDe } from "../api.js";
import { h, cabecera, boton, insignia, avisar } from "../ui.js";

const CAPA_ORDEN = ["lectura", "consulta_nucleo", "escritura"];
const CAPA_ETIQUETA = {
  lectura: "Lectura",
  consulta_nucleo: "Núcleo",
  escritura: "Escritura",
};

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

  async function copiar(texto, aviso = "Copiado") {
    await navigator.clipboard.writeText(texto);
    avisar(aviso);
  }

  const filaHerramienta = (t) => h("li", { class: "mcp-herramienta" },
    h("div", { class: "mcp-herramienta-cabeza" },
      h("code", { class: "mcp-herramienta-nombre", texto: t.nombre }),
      insignia(CAPA_ETIQUETA[t.capa] || t.capa || "lectura", t.capa === "escritura" ? "aviso" : (t.capa === "consulta_nucleo" ? "acento" : "")),
      t.requeridos?.length ? insignia(t.requeridos.join(", ")) : insignia("sin args")),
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
    cabecera("MCP", "Gobernanza para agentes locales.",
      boton("Conectar", () => ir("conectar"), { clase: "pequeno", icono: "conectar" }),
      boton("Agentes", () => ir("agentes"), { clase: "pequeno fantasma", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro",
      texto: "Servidor stdio con lectura, consulta de núcleo y escritura solo tras confirmación humana (frase o UXYNGRAPHAR_HUMANO=1)." }),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("header", { class: "mcp-bloque-cabeza" },
        h("h2", { texto: "Arranque" }),
        datos.escritura_confirmada ? insignia("escritura confirmada", "aviso") : insignia("solo lectura", "bien")),
      h("p", { class: "tenue",
        texto: `Protocolo ${datos.protocolo}. Capas: ${(datos.capas || []).join(", ") || "lectura"}.` }),
      h("div", { class: "mcp-comando" },
        h("code", { texto: datos.comando || "uxyngraphar mcp" }),
        boton("Copiar", () => copiar(datos.comando || "uxyngraphar mcp", "Comando copiado"), { clase: "pequeno fantasma", icono: "copiar" })),
      vinculados.length
        ? h("p", { class: "tenue",
          texto: `${vinculados.length} agente${vinculados.length === 1 ? "" : "s"} ya lo usan en algún proyecto.` })
        : h("p", { class: "tenue", texto: "Ningún agente vinculado. Usa Conectar o Agentes." })),
    ...CAPA_ORDEN.filter((c) => porCapa[c]?.length).map((capa) =>
      h("section", { class: "tarjeta pila mcp-bloque" },
        h("header", { class: "mcp-bloque-cabeza" },
          h("h2", { texto: CAPA_ETIQUETA[capa] || capa }),
          h("span", { class: "agentes-grupo-cuenta", texto: String(porCapa[capa].length) })),
        capa === "escritura"
          ? h("p", { class: "tenue",
            texto: "Primera llamada sin confirmación → JSON con requiere_confirmacion. La persona aprueba la frase; el agente rellama." })
          : null,
        h("ul", { class: "lista mcp-herramientas" }, ...porCapa[capa].map(filaHerramienta)))),
    h("section", { class: "tarjeta pila mcp-bloque" },
      h("h2", { texto: "Configurar a mano" }),
      h("p", { class: "tenue",
        texto: "Para Grok u otro cliente sin conector automático. Mejor: sección Conectar con prompt humano." }),
      h("pre", { class: "informe mcp-manual", texto: manual }),
      h("div", { class: "fila" },
        boton("Copiar JSON", () => copiar(manual, "Configuración copiada"), { clase: "pequeno", icono: "copiar" }),
        boton("Abrir Conectar", () => ir("conectar"), { clase: "pequeno fantasma", icono: "conectar" }))),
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
