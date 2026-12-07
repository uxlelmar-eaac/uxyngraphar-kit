// Home: core alerts, systems in progress and shortcuts to local agents (1.7.0).

import { get, post, catalog } from "../api.js";
import { h, header, button, badge, notify } from "../ui.js";
import { t } from "../i18n/index.js";
import { agregarProyectos } from "../explorer.js";                       // explorer.js: migrated in a later batch
import { tarjetaProyecto } from "./projects.js";                          // projects.js: migrated in a later batch
import { resolverEstado, leerOrigen, desdePendientes } from "./creator-state.js"; // creator-state.js: later batch

export const hasSession = (account) => Boolean(account && account.tipo && account.tipo !== "ninguna");

async function inProgressCard(m, go, projects, published = false) {
  const inProjects = (projects || [])
    .filter((p) => p.existe && (p.sistemas || []).includes(m.id))
    .map((p) => p.nombre);
  let pending = desdePendientes(null);
  try {
    pending = desdePendientes(await get("/api/catalog/pending", { id: m.id }));
  } catch { /* */ }
  const state = resolverEstado({
    tieneSistema: true,
    propuestas: 0,
    errores: pending.errores,
    marcadores: pending.marcadores,
    siguiente: pending.siguiente,
    listo: pending.listo,
    valido: pending.valido,
    alDia: true,
    enEquipo: true,
    enProyecto: inProjects,
    publicado: published,
    origen: leerOrigen(m.id),
  });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" },
      h("div", {}, h("h3", { text: m.titulo || m.id }), h("code", { class: "tenue", text: m.id })),
      badge(state.ciclo.etiqueta)),
    h("p", { class: "tenue", text: state.detalle }),
    state.ciclo.siguienteCiclo ? h("p", { class: "tenue", text: state.ciclo.siguienteCiclo }) : null,
    h("div", { class: "fila" },
      inProjects.length ? badge(t("home.badge.installed"), "bien") : badge(t("home.badge.device"), "bien"),
      published ? badge(t("home.badge.market"), "acento") : null,
      (m.errores || []).length ? badge(t("home.badge.missing"), "nota") : null),
    h("div", { class: "acciones" },
      button(t("home.open_editor"), () => go("editor", { sistema: m.id }), { class: "primario pequeno", icono: "editar" })));
}

export async function vista(_params, { ir: go }) {
  const [projects, cat, tool, account] = await Promise.all([
    get("/api/projects"),
    catalog(true).catch(() => []),
    get("/api/tool"),
    get("/api/account").catch(() => null),
  ]);
  const signedIn = hasSession(account);
  let drafts = [];
  if (signedIn) {
    try { drafts = await get("/api/creator/drafts"); } catch { /* offline or expired session */ }
  }

  const withUpdates = projects.filter((p) => p.actualizables > 0);
  const modified = projects.filter((p) => p.alterados > 0);
  const attention = [...new Set([...modified, ...withUpdates])];

  const notices = h("div", { class: "pila" });
  const ACTIONS = {
    actualizar: [t("home.notice.update"), () => go("account")],
    reparar: [t("home.notice.repair"), async () => { await post("/api/tool/repair", { proyectos: true }); notify(t("home.notice.repaired")); go("home"); }],
    abrir: [(a) => a?.ruta ? t("home.notice.open_project") : t("home.notice.open"), (a) => (a?.ruta ? go("project", { ruta: a.ruta }) : go("connections"))],
  };
  get("/api/notices").then((items) => {
    notices.replaceChildren(...items.map((a) => {
      const bad = a.tipo === "interrumpida" || a.tipo === "flujo" || a.tipo === "integridad" || a.tipo === "protecciones";
      const action = ACTIONS[a.accion];
      let label = t("home.notice.open");
      let fn = () => go("conexiones");
      if (action) {
        label = typeof action[0] === "function" ? action[0](a) : action[0];
        fn = () => action[1](a);
      }
      return h("div", { class: `banda ${bad ? "mal" : "acento"}` },
        h("b", { text: a.mensaje }), h("span", { class: "espacio" }),
        button(label, fn, { class: "primario pequeno" }));
    }));
  }).catch(() => {});

  const localIds = new Set(cat.map((m) => m.id));
  const isPublished = (slug) => {
    const b = (drafts || []).find((x) => x.slug === slug);
    return !!(b && (b.version_publicada || b.publicado));
  };
  const webOnly = (drafts || []).filter((b) => !localIds.has(b.slug));
  const inProgress = [
    ...cat.slice(0, 8),
    ...webOnly.slice(0, 4).map((b) => ({
      id: b.slug,
      titulo: b.titulo || b.slug,
      errores: [],
      soloWeb: true,
      publicado: !!(b.version_publicada || b.publicado),
    })),
  ];

  const systemsGrid = h("div", { class: "rejilla" });
  if (inProgress.length) {
    const cards = await Promise.all(inProgress.map(async (m) => {
      if (m.soloWeb) {
        return h("div", { class: "tarjeta tarjeta-item" },
          h("div", { class: "fila separada" },
            h("h3", { text: m.titulo }),
            h("span", { class: "fila" },
              badge(t("home.badge.web"), "acento"),
              m.publicado ? badge(t("home.badge.market"), "acento") : null)),
          h("p", { class: "tenue", text: t("home.draft.text") }),
          h("div", { class: "acciones" },
            button(t("home.open_editor"), () => go("editor", { sistema: m.id }), { class: "primario pequeno", icono: "editar" })));
      }
      return inProgressCard(m, go, projects, isPublished(m.id));
    }));
    systemsGrid.append(...cards);
  }

  return h("div", {},
    header(t("home.title"), t("home.subtitle")),
    notices,
    h("div", { class: "seccion" },
      h("div", { class: "fila separada" },
        h("h2", { text: t("home.section.in_progress") }),
        button(t("home.new_system"), () => go("creador"), { class: "pequeno", icono: "mas" })),
      inProgress.length
        ? systemsGrid
        : h("div", { class: "tarjeta" },
          h("p", { text: t("home.empty.text") }),
          h("p", { class: "tenue", text: t("home.empty.hint") }),
          button(t("home.create_system"), () => go("creador"), { class: "primario", icono: "mas" }))),
    h("div", { class: "seccion" }, h("h2", { text: t("home.section.shortcuts") }),
      h("div", { class: "rejilla" },
        button(t("nav.editor"), () => go("editor"), { class: "grande", icono: "editar" }),
        button(t("nav.agents"), () => go("agentes"), { class: "grande", icono: "conexiones" }),
        button(t("nav.systems"), () => go("mis-sistemas"), { class: "grande", icono: "carpeta" }),
        button(t("home.shortcut.add_project"), async () => { if ((await agregarProyectos()).length) go("proyectos"); }, { class: "grande", icono: "mas" }),
      )),
    attention.length ? h("div", { class: "seccion" }, h("h2", { text: t("home.section.attention") }),
      h("div", { class: "rejilla" }, attention.map((p) => tarjetaProyecto(p, go)))) : null,
    !projects.length ? h("div", { class: "seccion tarjeta" }, h("h2", { text: t("home.section.empty") }),
      h("p", { class: "tenue", text: t("home.empty.pick") }),
      button(t("home.add_projects"), async () => { if ((await agregarProyectos()).length) go("proyectos"); }, { class: "primario", icono: "mas" })) : null,
    h("p", { class: "tenue", style: "margin-top:28px", text: `uxyngraphar ${tool.version}` + (tool.instalada ? "" : t("home.repo_copy")) }),
  );
}
