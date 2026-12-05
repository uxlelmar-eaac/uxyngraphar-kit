// Connect: human copy-paste text so the local agent wires project + MCP.

import { get, baseName } from "../api.js";
import { t } from "../i18n/index.js";
import { h, header, button, badge, notify, clear } from "../ui.js";

export async function vista(params, { ir: go }) {
  const initial = await get("/api/connect", {
    agente: params.agente || "cursor",
    proyecto: params.proyecto || "",
  });

  const agentSelect = h("select", { "aria-label": t("connect.agent_aria"), class: "agentes-sel" });
  const projectSelect = h("select", { "aria-label": t("connect.project_aria"), class: "agentes-sel" });
  const zone = h("div", { class: "conectar-resultado" });

  function fillAgents() {
    clear(agentSelect);
    for (const a of initial.agentes || []) {
      const o = h("option", { value: a.id, text: a.nombre + (a.detectado ? "" : t("connect.not_detected")) });
      if (a.id === (params.agente || "cursor")) o.selected = true;
      agentSelect.append(o);
    }
    if (!agentSelect.options.length) {
      agentSelect.append(h("option", { value: "cursor", text: "Cursor" }));
    }
  }

  function fillProjects() {
    clear(projectSelect);
    const list = initial.proyectos || [];
    if (!list.length) {
      projectSelect.append(h("option", { value: "", text: t("connect.add_project_first") }));
      return;
    }
    for (const p of list) {
      const o = h("option", { value: p.ruta, text: p.nombre || baseName(p.ruta) });
      if (p.ruta === params.proyecto) o.selected = true;
      projectSelect.append(o);
    }
    if (!params.proyecto) projectSelect.selectedIndex = 0;
  }

  async function refresh() {
    const agent = agentSelect.value || "cursor";
    const project = projectSelect.value || "";
    clear(zone, h("div", { class: "cargando" }, t("connect.generating")));
    const data = await get("/api/connect", { agente: agent, proyecto: project });
    const txt = data.texto || {};
    if (txt.error) {
      clear(zone, h("div", { class: "banda mal" }, txt.error));
      return;
    }
    async function copy(text, message) {
      await navigator.clipboard.writeText(text);
      notify(message);
    }
    clear(zone,
      h("section", { class: "tarjeta pila conectar-bloque" },
        h("header", { class: "mcp-bloque-cabeza" },
          h("h2", { text: txt.titulo || t("connect.fallback_title") }),
          txt.mcp_automatico ? badge(t("connect.badge_auto"), "bien") : badge(t("connect.badge_manual"), "aviso")),
        h("ol", { class: "conectar-pasos" },
          ...(txt.pasos || []).map((p) => h("li", { text: p }))),
        h("div", { class: "fila" },
          button(t("connect.copy_prompt"), () => copy(txt.prompt || "", t("connect.prompt_copied")), { class: "primario", icono: "copiar" }),
          button(t("connect.copy_cli"), () => copy(txt.comando_cli || "", t("mcp.command_copied")), { class: "pequeno fantasma", icono: "copiar" }),
          button(t("connect.go_agents"), () => go("agentes"), { class: "pequeno fantasma", icono: "conexiones" }),
          button(t("connect.go_mcp"), () => go("mcp"), { class: "pequeno fantasma", icono: "mcp" }))),
      h("section", { class: "tarjeta pila conectar-bloque" },
        h("h2", { text: t("connect.prompt_title") }),
        h("p", { class: "tenue", text: t("connect.prompt_hint") }),
        h("pre", { class: "informe mcp-manual conectar-prompt", text: txt.prompt || "" })),
      txt.json_mcp
        ? h("section", { class: "tarjeta pila conectar-bloque" },
          h("h2", { text: t("connect.json_title") }),
          h("pre", { class: "informe mcp-manual", text: JSON.stringify(txt.json_mcp, null, 2) }),
          button(t("mcp.manual_copy"), () => copy(JSON.stringify(txt.json_mcp, null, 2), t("connect.json_copied")), {
            class: "pequeno", icono: "copiar",
          }))
        : null);
  }

  fillAgents();
  fillProjects();
  agentSelect.addEventListener("change", refresh);
  projectSelect.addEventListener("change", refresh);
  refresh();

  return h("div", { class: "conectar-pagina" },
    header(t("connect.title"), t("connect.subtitle"),
      button(t("nav.agents"), () => go("agentes"), { class: "pequeno", icono: "conexiones" })),
    h("p", { class: "tenue mcp-intro", text: t("connect.intro") }),
    h("div", { class: "agentes-contexto conectar-contexto" },
      h("div", { class: "agentes-contexto-campos" },
        h("label", { class: "agentes-label" },
          h("span", { class: "agentes-label-txt", text: t("connect.agent_aria") }), agentSelect),
        h("label", { class: "agentes-label" },
          h("span", { class: "agentes-label-txt", text: t("connect.project_aria") }), projectSelect))),
    zone);
}
