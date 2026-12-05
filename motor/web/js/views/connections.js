// Agents: links with local agents (Claude Code, Cursor, Codex, Gemini CLI, OpenCode...).

import { get, post, baseName } from "../api.js";
import { t } from "../i18n/index.js";
import { h, header, button, notify, dialog, pickMany } from "../ui.js";

const MISSING_KEY = "uxyn-agentes-ausentes-abiertos";

function monogram(name) {
  const noise = /^(cli|code|vs|code\)?|\(vs)$/i;
  const parts = String(name || "").trim().split(/[\s/]+/).filter(Boolean);
  const useful = parts.filter((p) => !noise.test(p.replace(/[()]/g, "")));
  const base = useful.length ? useful : parts;
  if (!base.length) return "?";
  if (base.length === 1) return base[0].slice(0, 2).toUpperCase();
  return (base[0][0] + base[1][0]).toUpperCase();
}

export async function vista(_params, { recargar: reload }) {
  const [data, projects] = await Promise.all([
    get("/api/connections"),
    get("/api/projects"),
  ]);
  const existing = projects.filter((p) => p.existe);

  async function pick(agent, action) {
    const options = (action === "desconectar" ? projects.filter((p) => agent.proyectos.includes(p.ruta)) : existing)
      .map((p) => ({ value: p.ruta, title: p.nombre || baseName(p.ruta), detail: p.ruta }));
    const checked = action === "desconectar"
      ? agent.proyectos
      : options.map((o) => o.value).filter((r) => !agent.proyectos.includes(r));
    if (!options.length) {
      notify(action === "conectar"
        ? t("agents.connect_first")
        : t("agents.not_connected"), "mal");
      return;
    }
    const sel = pickMany(options, checked);
    const picked = await dialog({
      title: `${action === "conectar" ? t("agents.connect") : t("agents.disconnect")} ${agent.nombre}`,
      content: h("div", { class: "pila" },
        h("p", { class: "tenue", text: action === "conectar"
          ? t("agents.connect_text", { file: agent.instrucciones }) + (agent.mcp ? t("agents.connect_mcp") : ".")
          : t("agents.disconnect_text") }),
        sel.node),
      actions: [{
        text: action === "conectar" ? t("agents.connect") : t("agents.disconnect"),
        class: action === "conectar" ? "primario" : "peligro",
        action: () => sel.values(),
      }],
    });
    if (!picked?.length) return;
    await post(`/api/conexiones/${action}`, { agente: agent.id, proyectos: picked });
    notify(`${agent.nombre}: ${action === "conectar" ? t("agents.connected") : t("agents.disconnected")}`);
    reload();
  }

  function agentCard(a) {
    const connected = a.proyectos.length > 0;
    const state = !a.detectado ? "ausente" : (connected ? "conectado" : "listo");
    const detail = connected
      ? a.proyectos.map(baseName).join(", ")
      : (a.detectado ? t("mcp.detected_unlinked") : t("mcp.not_on_device"));
    const label = connected
      ? t("agents.project_count", { count: a.proyectos.length })
      : (a.detectado ? t("agents.ready") : t("agents.missing"));

    const actions = [];
    if (a.detectado) {
      actions.push(button(connected ? t("agents.add") : t("agents.connect"), () => pick(a, "conectar"), {
        class: connected ? "pequeno fantasma" : "pequeno",
      }));
      if (connected) {
        actions.push(button(t("agents.remove"), () => pick(a, "desconectar"), { class: "pequeno fantasma" }));
      }
    }

    return h("article", {
      class: `agentes-fila ${state}`,
      role: "listitem",
      "data-agente": a.id,
      title: detail,
    },
      h("div", { class: "agentes-fila-marca", "aria-hidden": "true" },
        h("span", { class: "agentes-mono", text: monogram(a.nombre) }),
        h("span", { class: "agentes-fila-punto" })),
      h("div", { class: "agentes-fila-cuerpo" },
        h("strong", { class: "agentes-fila-nombre", text: a.nombre }),
        h("p", { class: "agentes-fila-detalle" },
          h("span", { class: `agentes-estado agentes-estado-${state}`, text: label }),
          h("span", { class: "agentes-fila-sep", "aria-hidden": "true", text: "\u00B7" }),
          h("span", { text: connected
            ? a.proyectos.map(baseName).join(", ")
            : (a.detectado ? t("agents.unlinked") : t("agents.not_installed")) }))),
      actions.length
        ? h("div", { class: "agentes-fila-acciones" }, ...actions)
        : null);
  }

  function group(title, agents, { empty } = {}) {
    if (!agents.length && !empty) return null;
    const body = h("div", { class: "agentes-grupo-lista", role: "list" },
      agents.length
        ? agents.map(agentCard)
        : h("p", { class: "agentes-grupo-vacio", text: empty || t("agents.none") }));
    return h("section", { class: "tarjeta agentes-grupo" },
      h("header", { class: "agentes-grupo-cabeza" },
        h("h3", { class: "agentes-grupo-titulo", text: title }),
        h("span", { class: "agentes-grupo-cuenta", text: String(agents.length) })),
      body);
  }

  let missingOpen = false;
  try {
    missingOpen = localStorage.getItem(MISSING_KEY) === "1";
  } catch { /* */ }

  const linked = data.agentes.filter((a) => a.proyectos.length > 0);
  const available = data.agentes.filter((a) => a.detectado && !a.proyectos.length);
  const missing = data.agentes.filter((a) => !a.detectado);

  const summary = linked.length
    ? t("agents.summary.linked", { count: linked.length })
    : (available.length
      ? t("agents.summary.ready", { count: available.length })
      : t("agents.summary.none"));

  const missingDetails = h("details", { class: "tarjeta agentes-ausentes" },
    h("summary", { class: "agentes-ausentes-sumario" },
      h("span", { text: t("agents.not_detected") }),
      h("span", { class: "agentes-grupo-cuenta", text: String(missing.length) })),
    h("div", { class: "agentes-grupo-lista", role: "list" }, ...missing.map(agentCard)));
  if (missingOpen) missingDetails.open = true;
  missingDetails.addEventListener("toggle", () => {
    try { localStorage.setItem(MISSING_KEY, missingDetails.open ? "1" : "0"); } catch { /* */ }
  });

  return h("div", { class: "agentes-pagina" },
    header(t("agents.title"), summary),
    h("div", { class: "agentes-pagina-cuerpo" },
      group(t("agents.group.linked"), linked, { empty: t("agents.group.linked_empty") }),
      group(t("agents.group.device"), available),
      missing.length ? missingDetails : null));
}
