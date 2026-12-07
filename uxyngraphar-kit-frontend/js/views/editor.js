// Editor: context bar (project / system) + Edit | Review mode.

import { get, baseName, catalog } from "../api.js";
import { h, clear } from "../ui.js";
import { t } from "../i18n/index.js";
import {
  montarWorkspace as mountWorkspace, leerContexto as readContext, guardarContexto as saveContext,
  opcionesSistemas as systemOptions, parseValorSistema as parseSystemValue,
} from "./agents-live.js";                                        // agents-live.js: migrated in a later batch
import { montarRevision as mountReview } from "./review.js";     // review.js: migrated in a later batch

export async function vista(params, { ir: go }) {
  const [projects, cat] = await Promise.all([
    get("/api/projects"),
    catalog(true).catch(() => []),
  ]);
  const existing = projects.filter((p) => p.existe);
  const ctx = readContext();
  if (params.sistema || params.repo) {
    if (params.repo !== undefined) ctx.repo = params.repo;
    if (params.sistema) {
      ctx.sistema = params.sistema.startsWith("local:") || params.sistema.startsWith("inst:")
        ? params.sistema
        : `local:${params.sistema}`;
    } else if (params.repo) {
      const project = existing.find((p) => p.ruta === params.repo);
      ctx.sistema = project?.sistemas?.length ? `inst:${params.repo}:${project.sistemas[0]}` : "";
    }
    saveContext(ctx);
  }
  let viewMode = params.vista === "revisar" ? "revisar" : "editar";
  let initialFile = params.archivo || "";

  let activeWorkspace = null;
  const ideZone = h("div", { class: "agentes-ide" });
  const projectSelect = h("select", { "aria-label": t("editor.project_aria"), class: "agentes-sel" });
  const systemSelect = h("select", { "aria-label": t("editor.system_aria"), class: "agentes-sel" });
  const systemMeta = h("span", { class: "agentes-contexto-meta", text: "" });
  const modeSwitch = h("div", { class: "segmentado editor-modo-switch", role: "group", "aria-label": t("editor.mode_aria"), hidden: true });

  function renderSwitch(show) {
    modeSwitch.hidden = !show;
    if (!show) return;
    clear(modeSwitch,
      ...[["editar", t("editor.mode.edit")], ["revisar", t("editor.mode.review")]].map(([m, label]) => h("button", {
        type: "button",
        class: "segmento",
        "aria-pressed": String(viewMode === m),
        onclick: () => {
          if (viewMode === m) return;
          viewMode = m;
          renderSwitch(true);
          mountIde();
        },
      }, label)));
  }

  clear(projectSelect,
    h("option", { value: "", text: t("editor.local_only") }),
    ...existing.map((p) => h("option", {
      value: p.ruta,
      text: p.nombre || baseName(p.ruta),
      selected: ctx.repo === p.ruta,
    })));

  function updateMeta() {
    const value = systemSelect.value || "";
    if (!value) {
      systemMeta.textContent = t("editor.pick_hint");
      systemMeta.dataset.modo = "";
      renderSwitch(false);
      return;
    }
    const { modo } = parseSystemValue(value);
    if (modo === "instalado") {
      systemMeta.textContent = t("editor.meta.installed");
      systemMeta.dataset.modo = "instalado";
      viewMode = "editar";
      renderSwitch(false);
    } else {
      systemMeta.textContent = viewMode === "revisar" ? t("editor.meta.review") : t("editor.meta.local");
      systemMeta.dataset.modo = "local";
      renderSwitch(true);
    }
  }

  async function refreshSystems() {
    const repo = projectSelect.value || "";
    const options = await systemOptions(repo, projects, cat);
    const preferred = ctx.sistema;
    clear(systemSelect,
      h("option", { value: "", text: options.length ? t("editor.choose_system") : t("editor.no_systems") }),
      ...options.map((o) => h("option", {
        value: o.valor,
        text: `${o.titulo} \u00B7 ${o.detalle}`,
        selected: o.valor === preferred || (!preferred && false),
      })));
    if (preferred && ![...systemSelect.options].some((o) => o.value === preferred)) {
      systemSelect.value = "";
    } else if (preferred) {
      systemSelect.value = preferred;
    }
    updateMeta();
  }

  async function mountIde() {
    activeWorkspace?.parar?.();
    activeWorkspace = null;
    const repo = projectSelect.value || "";
    const value = systemSelect.value || "";
    saveContext({ repo, sistema: value });
    updateMeta();
    const { modo, id, repo: systemRepo } = parseSystemValue(value);
    clear(ideZone, h("p", { class: "tenue", text: t("common.loading") }));
    try {
      let ws;
      if (id && modo !== "instalado" && viewMode === "revisar") {
        ws = await mountReview({ sistemaId: id, archivo: initialFile });
        initialFile = "";
      } else {
        ws = await mountWorkspace({
          repo: modo === "instalado" ? (systemRepo || repo) : "",
          sistemaId: id,
          modo: modo || (id ? "local" : ""),
          ir: go,
        });
      }
      activeWorkspace = ws;
      clear(ideZone, ws.nodo);
    } catch (e) {
      clear(ideZone, h("div", { class: "banda mal", text: e.message || String(e) }));
    }
  }

  projectSelect.addEventListener("change", async () => {
    ctx.repo = projectSelect.value;
    ctx.sistema = "";
    saveContext(ctx);
    await refreshSystems();
    await mountIde();
  });
  systemSelect.addEventListener("change", () => mountIde());

  await refreshSystems();

  const contextBar = h("div", { class: "agentes-contexto" },
    h("div", { class: "agentes-contexto-campos" },
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", text: t("editor.project_aria") }),
        projectSelect),
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", text: t("editor.system_aria") }),
        systemSelect)),
    h("div", { class: "agentes-contexto-lado" }, modeSwitch, systemMeta));

  const mainArea = h("div", { class: "agentes-principal" }, contextBar, ideZone);
  const root = h("div", { class: "agentes-workspace" }, mainArea);

  root.addEventListener("DOMNodeRemovedFromDocument", () => activeWorkspace?.parar?.(), { once: true });

  await mountIde();
  return root;
}
