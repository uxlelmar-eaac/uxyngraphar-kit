// Conectar: texto humano copy-paste para que el agente local cablee proyecto + MCP.

import { obtener, nombreDe } from "../api.js";
import { t } from "../i18n/index.js";
import { h, cabecera, boton, insignia, avisar, vaciar } from "../ui.js";

export async function vista(params, { ir }) {
  const inicial = await obtener("/api/connect", {
    agente: params.agente || "cursor",
    proyecto: params.proyecto || "",
  });

  const selAgente = h("select", { "aria-label": "Agente", class: "agentes-sel" });
  const selProyecto = h("select", { "aria-label": "Proyecto", class: "agentes-sel" });
  const zona = h("div", { class: "conectar-resultado" });

  function opcionesAgentes() {
    vaciar(selAgente);
    for (const a of inicial.agentes || []) {
      const o = h("option", { value: a.id, texto: a.nombre + (a.detectado ? "" : " (no detectado)") });
      if (a.id === (params.agente || "cursor")) o.selected = true;
      selAgente.append(o);
    }
    if (!selAgente.options.length) {
      selAgente.append(h("option", { value: "cursor", texto: "Cursor" }));
    }
  }

  function opcionesProyectos() {
    vaciar(selProyecto);
    const lista = inicial.proyectos || [];
    if (!lista.length) {
      selProyecto.append(h("option", { value: "", texto: "Añade un proyecto en Proyectos" }));
      return;
    }
    for (const p of lista) {
      const o = h("option", { value: p.ruta, texto: p.nombre || nombreDe(p.ruta) });
      if (p.ruta === params.proyecto) o.selected = true;
      selProyecto.append(o);
    }
    if (!params.proyecto) selProyecto.selectedIndex = 0;
  }

  async function refrescar() {
    const agente = selAgente.value || "cursor";
    const proyecto = selProyecto.value || "";
    vaciar(zona, h("div", { class: "cargando" }, "Generando texto…"));
    const datos = await obtener("/api/connect", { agente, proyecto });
    const t = datos.texto || {};
    if (t.error) {
      vaciar(zona, h("div", { class: "banda mal" }, t.error));
      return;
    }
    async function copiar(texto, aviso) {
      await navigator.clipboard.writeText(texto);
      avisar(aviso);
    }
    vaciar(zona,
      h("section", { class: "tarjeta pila conectar-bloque" },
        h("header", { class: "mcp-bloque-cabeza" },
          h("h2", { texto: t.titulo || "Conectar" }),
          t.mcp_automatico ? insignia("MCP auto", "bien") : insignia("MCP a mano", "aviso")),
        h("ol", { class: "conectar-pasos" },
          ...(t.pasos || []).map((p) => h("li", { texto: p }))),
        h("div", { class: "fila" },
          boton("Copiar prompt", () => copiar(t.prompt || "", "Prompt copiado"), { clase: "primario", icono: "copiar" }),
          boton("Copiar comando CLI", () => copiar(t.comando_cli || "", "Comando copiado"), { clase: "pequeno fantasma", icono: "copiar" }),
          boton("Ir a Agentes", () => ir("agentes"), { clase: "pequeno fantasma", icono: "conexiones" }),
          boton("Ir a MCP", () => ir("mcp"), { clase: "pequeno fantasma", icono: "mcp" }))),
      h("section", { class: "tarjeta pila conectar-bloque" },
        h("h2", { texto: "Prompt para el agente" }),
        h("p", { class: "tenue", texto: "Pégalo en el chat del agente. Él ejecuta el CLI y deja el MCP listo." }),
        h("pre", { class: "informe mcp-manual conectar-prompt", texto: t.prompt || "" })),
      t.json_mcp
        ? h("section", { class: "tarjeta pila conectar-bloque" },
          h("h2", { texto: "JSON MCP (rescate)" }),
          h("pre", { class: "informe mcp-manual", texto: JSON.stringify(t.json_mcp, null, 2) }),
          boton("Copiar JSON", () => copiar(JSON.stringify(t.json_mcp, null, 2), "JSON copiado"), {
            clase: "pequeno", icono: "copiar",
          }))
        : null);
  }

  opcionesAgentes();
  opcionesProyectos();
  selAgente.addEventListener("change", refrescar);
  selProyecto.addEventListener("change", refrescar);
  refrescar();

  return h("div", { class: "conectar-pagina" },
    cabecera(t("connect.title"), t("connect.subtitle"),
      boton("Agentes", () => ir("agentes"), { clase: "pequeno", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro",
      texto: "Elige agente y proyecto, copia el prompt y pégalo en el chat. El agente conecta uxyngraphar (instrucciones + MCP) sin que edites JSON a mano." }),
    h("div", { class: "agentes-contexto conectar-contexto" },
      h("div", { class: "agentes-contexto-campos" },
        h("label", { class: "agentes-label" },
          h("span", { class: "agentes-label-txt", texto: "Agente" }), selAgente),
        h("label", { class: "agentes-label" },
          h("span", { class: "agentes-label-txt", texto: "Proyecto" }), selProyecto))),
    zona);
}
