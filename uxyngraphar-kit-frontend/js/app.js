// Panel bootstrap: #/section navigation, heartbeat so the server knows a tab is open, and shutdown.
// Areas: home, editor, agents, connect, MCP, projects, systems, flows, account.

import { redeemCode, CAME_WITH_CODE, WELCOME_IN_URL, get, post, startHeartbeat, onDisconnect, onSessionLost, waitForServer } from "./api.js";
import { h, clear, icon, loading, notify, confirm } from "./ui.js";
import { initI18n, setLocale, getLocale, t } from "./i18n/index.js";
import * as home from "./views/home.js";
import * as editor from "./views/editor.js";
import * as projects from "./views/projects.js";
import * as project from "./views/project.js";
import * as flows from "./views/flows.js";
import * as tool from "./views/tool.js";
import * as creator from "./views/creator-systems.js";
import * as mySystems from "./views/my-systems.js";
import * as connections from "./views/connections.js";
import * as connect from "./views/connect.js";
import * as mcp from "./views/mcp.js";
import * as logs from "./views/logs.js";
import * as account from "./views/account.js";
import * as welcome from "./views/welcome.js";
import * as review from "./views/review.js";

const VIEWS = {
  // Canonical EN routes
  home, editor,
  projects, project, flows, creator, workshop: creator,
  connections, agents: connections, connect, mcp, tool, logs, account, welcome,
  "my-systems": mySystems, systems: mySystems, review,
  // Legacy ES aliases (kept while old links and saved panels exist)
  inicio: home, proyectos: projects, proyecto: project, flujos: flows, creador: creator,
  conexiones: connections, conectar: connect, herramienta: tool, cuenta: account, bienvenida: welcome,
  "mis-sistemas": mySystems,
  revision: review,
  taller: creator,
  sistemas: mySystems,
  agentes: connections,
};
// Values are the sidebar section ids from index.html (`data-seccion`), still in Spanish until the
// HTML/CSS phase.
const SECTION_OF = {
  home: "inicio", welcome: "inicio", bienvenida: "inicio",
  editor: "editor", review: "editor", revision: "editor",
  projects: "proyectos", project: "proyectos", proyecto: "proyectos",
  creator: "mis-sistemas", workshop: "mis-sistemas", taller: "mis-sistemas", creador: "mis-sistemas",
  "my-systems": "mis-sistemas", systems: "mis-sistemas", "mis-sistemas": "mis-sistemas", sistemas: "mis-sistemas",
  connections: "agentes", agents: "agentes", conexiones: "agentes", agentes: "agentes",
  connect: "conectar", conectar: "conectar",
  mcp: "mcp",
  tool: "cuenta", herramienta: "cuenta", logs: "cuenta", account: "cuenta", cuenta: "cuenta",
  flows: "flujos", flujos: "flujos",
};
const main = document.getElementById("contenido");
function currentRoute() {
  const clean = location.hash.replace(/^#\/?/, "");
  if (!clean || clean.startsWith("t=")) return { view: "inicio", params: {} };
  const [view, query] = clean.split("?");
  return { view: VIEWS[view] ? view : "inicio", params: Object.fromEntries(new URLSearchParams(query || "")) };
}

export function go(view, params) {
  const destination = "#/" + view + (params ? "?" + new URLSearchParams(params) : "");
  if (location.hash === destination) render();
  else location.hash = destination;
}

let renderSeq = 0;
async function render() {
  const { view, params } = currentRoute();
  const mine = ++renderSeq;
  for (const a of document.querySelectorAll("#navegacion a")) {
    a.classList.toggle("activo", a.dataset.seccion === (SECTION_OF[view] || view));
    if (a.dataset.seccion === (SECTION_OF[view] || view)) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  clear(main, loading());
  try {
    // `{ ir, recargar }` and `.vista` are the view contract; they keep their names until the views migrate.
    const node = await VIEWS[view].vista(params, { ir: go, recargar: render });
    if (mine === renderSeq) clear(main, node);
  } catch (e) {
    if (mine === renderSeq) clear(main, h("div", { class: "banda mal" }, e.message || String(e)));
  }
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

const SIDEBAR_KEY = "uxyn-lateral-colapsado";

function sidebarCollapsed() {
  try { return localStorage.getItem(SIDEBAR_KEY) === "1"; } catch { return false; }
}

function applySidebar(collapsed) {
  const frame = document.querySelector(".marco");
  const fold = document.getElementById("plegar-lateral");
  if (!frame || !fold) return;
  frame.classList.toggle("lateral-colapsado", collapsed);
  fold.setAttribute("aria-expanded", collapsed ? "false" : "true");
  const label = collapsed ? t("nav.expand") : t("nav.collapse");
  fold.title = label;
  fold.setAttribute("aria-label", label);
  try { localStorage.setItem(SIDEBAR_KEY, collapsed ? "1" : "0"); } catch { /* no storage */ }
}

async function boot() {
  await initI18n();
  const langSelect = document.getElementById("panel-lang");
  if (langSelect) {
    langSelect.value = getLocale();
    langSelect.addEventListener("change", async () => {
      if (await setLocale(langSelect.value)) render();
    });
  }
  for (const a of document.querySelectorAll("#navegacion a")) a.prepend(icon(a.dataset.icono));
  const fold = document.getElementById("plegar-lateral");
  if (fold) {
    fold.replaceChildren(icon("plegar"));
    fold.addEventListener("click", () => applySidebar(!document.querySelector(".marco")?.classList.contains("lateral-colapsado")));
    applySidebar(sidebarCollapsed());
  }
  const close = document.getElementById("cerrar-panel");
  if (close && !close.querySelector("svg")) close.prepend(icon("cerrar"));
  try { localStorage.removeItem("uxyn-avanzado"); } catch { /* no storage */ }
  document.getElementById("cerrar-panel").addEventListener("click", async () => {
    const r = await confirm({ title: t("app.close.title"), text: t("app.close.text"), yes: t("common.close") });
    if (r) { await post("/api/close").catch(() => {}); showDisconnected("closed"); }
  });
  onDisconnect(() => showDisconnected("down"));
  onSessionLost(() => showDisconnected("no_session"));
  if (!(await redeemCode())) {
    history.replaceState(null, "", location.pathname);
    clear(main, h("div", { class: "banda mal" }, t("app.expired_link")));
    return;
  }
  let session;
  try {
    session = await get("/api/session");
  } catch (e) {
    clear(main, h("div", { class: "banda mal" }, e.message));
    return;
  }
  document.getElementById("desconectado").hidden = true;
  const sidebarVersion = document.getElementById("version-lateral");
  if (sidebarVersion) {
    sidebarVersion.textContent = `v${session.version}`;
    sidebarVersion.title = `uxyngraphar ${session.version}`;
  }
  startHeartbeat(Math.max(5, Math.min(20, Math.floor((session.inactividad || 60) / 4))), session.version, { newVersion: notifyNewVersion });
  window.addEventListener("hashchange", render);
  if (CAME_WITH_CODE) history.replaceState(null, "", location.pathname + ((session.bienvenida || WELCOME_IN_URL) ? "#/bienvenida" : "#/inicio"));
  render();
}

// Full-screen notices. The tab keeps beating: if the panel comes back (or it is reopened and the new
// tab leaves its cookie, valid for all the tabs on the same machine), it reloads on its own.
const DISCONNECT_KEYS = {
  closed: ["app.disconnect.closed.title", "app.disconnect.closed.text"],
  down: ["app.disconnect.down.title", "app.disconnect.down.text"],
  no_session: ["app.disconnect.no_session.title", "app.disconnect.no_session.text"],
};

function showDisconnected(reason = "closed") {
  const [titleKey, textKey] = DISCONNECT_KEYS[reason] || DISCONNECT_KEYS.closed;
  const layer = document.getElementById("desconectado");
  const card = layer.querySelector(".tarjeta");
  const nodes = [h("h2", { text: t(titleKey) }), h("p", { text: t(textKey) })];
  if (reason === "no_session" || reason === "down") {
    nodes.push(
      h("div", { class: "fila" },
        h("button", {
          type: "button",
          class: "primario",
          text: t("app.disconnect.retry", {}, "Reintentar conexión"),
          onclick: () => location.reload(),
        }),
      ),
    );
  }
  clear(card, ...nodes);
  layer.dataset.reason = reason;
  layer.hidden = false;
}

let newVersionNotified = false;
function notifyNewVersion(active, current) {
  if (newVersionNotified) return;
  newVersionNotified = true;
  const banner = h("div", { class: "banda", role: "status", id: "aviso-version-nueva" },
    h("span", { text: t("app.new_version.text", { active, current }) }),
    h("button", { type: "button", text: t("app.new_version.restart", { active }), onclick: async (ev) => {
      ev.currentTarget.disabled = true;
      ev.currentTarget.textContent = t("app.new_version.restarting");
      await post("/api/restart").catch(() => {});
      if (await waitForServer()) location.reload();
      else showDisconnected("down");
    } }));
  main.before(banner);
}

window.addEventListener("unhandledrejection", (e) => notify(e.reason?.message || t("common.error.generic"), "mal"));

// Spanish alias (1.x compatibility).
export { go as ir };

boot();
