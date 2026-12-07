// Right panel: templates, flow detail and journey visualization.

import { h, clear, button, icon, menu } from "../ui.js";
import { summary, flowIcon, MODOS } from "../flow.js";
import { FAMILIAS, formatDate, systemsText } from "./flows.preferences.js";
import { desdeProyecto } from "./flows.apply.js";
import { t } from "../i18n/index.js";

export function crearDetalleFlujos(ctx) {
  const {
    guardados: saved, titulos: titles, metaSistema: systemMeta, nombreSistema: systemName,
    derechaNodo: rightNode, estado: viewState, aplicar: apply, abrirEditor: openEditor, ir: go, recargar: reload,
    opcionesFlujo: flowOptions,
  } = ctx;

  function stepTimeline(id, { numero = null, etiqueta = "", iconoNombre = "", destacado = false } = {}) {
    const m = systemMeta(id);
    const fam = m.familia ? (t(FAMILIAS[m.familia]) || m.familia) : "";
    return h("button", {
      type: "button",
      class: `flujo-paso-item${destacado ? " destacado" : ""}`,
      title: t("flows_detail.open_in_editor", { name: m.titulo || id }),
      onclick: () => go("editor", { sistema: id }),
    },
      h("span", { class: `flujo-paso-marca${numero ? " numerado" : ""}`, text: numero ? String(numero) : "" },
        numero ? null : (iconoNombre ? flowIcon(iconoNombre) : icon("carpeta"))),
      h("div", { class: "flujo-paso-info" },
        h("div", { class: "flujo-paso-cabeza" },
          h("strong", { class: "flujo-paso-titulo", text: m.titulo || id }),
          etiqueta ? h("span", { class: `flujo-paso-rol${destacado ? " principal" : ""}`, text: etiqueta }) : null,
          fam ? h("span", { class: "flujo-paso-fam", text: fam }) : null),
        m.descripcion ? h("p", { class: "flujo-paso-desc", text: m.descripcion }) : null),
      h("span", { class: "flujo-paso-ir", "aria-hidden": "true" }, icon("editar")));
  }

  function pipelineVisual(g) {
    const f = g.flujo || {};
    const modeId = f.modo || "manual";
    const mode = MODOS[modeId] || MODOS.manual;
    const shown = new Set();
    const steps = [];

    if (modeId === "secuencia" && (f.secuencia || []).length) {
      f.secuencia.forEach((id, i) => {
        shown.add(id);
        steps.push(stepTimeline(id, { numero: i + 1 }));
      });
    } else if (modeId === "trabajar_con") {
      if (f.trabajar_con) {
        shown.add(f.trabajar_con);
        steps.push(stepTimeline(f.trabajar_con, { etiqueta: t("flow.editor.base_aria"), iconoNombre: "ancla", destacado: true }));
      }
      for (const id of (f.leer_por_defecto || [])) {
        if (!shown.has(id)) {
          shown.add(id);
          steps.push(stepTimeline(id, { etiqueta: t("flows_detail.context"), iconoNombre: "ojo" }));
        }
      }
    } else if (modeId === "leer_por_defecto") {
      for (const id of (f.leer_por_defecto || [])) {
        shown.add(id);
        steps.push(stepTimeline(id, { etiqueta: t("flows_detail.present"), iconoNombre: "ojo" }));
      }
    } else {
      for (const id of (g.sistemas || [])) {
        shown.add(id);
        steps.push(stepTimeline(id, { etiqueta: t("flows_detail.on_demand") }));
      }
    }

    const extras = (g.sistemas || []).filter((id) => !shown.has(id));
    const modeSubtitle = modeId === "secuencia"
      ? t("flows_detail.runs_steps", { count: steps.length })
      : modeId === "trabajar_con"
        ? t("flows_detail.base_always_text")
        : (mode.texto || summary(f, titles));

    const timeline = h("div", { class: "flujo-timeline" },
      h("div", { class: "flujo-extremo inicio" },
        h("span", { class: "flujo-extremo-icono" }, flowIcon("pedido")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { text: t("flow.diagram.you") }),
          h("span", { class: "tenue", text: modeSubtitle }))),
      steps.length
        ? h("div", { class: "flujo-timeline-pasos" }, ...steps)
        : h("div", { class: "flujo-timeline-vacio tenue", text: t("flows_detail.no_steps") }),
      h("div", { class: "flujo-extremo fin" },
        h("span", { class: "flujo-extremo-icono" }, flowIcon("resultado")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { text: t("flow.diagram.result") }),
          h("span", { class: "tenue", text: t("flows_detail.result_text") }))));

    return { timeline, extras };
  }

  function renderTemplates() {
    clear(rightNode,
      h("div", { class: "flujos-detalle-scroll" },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", {},
            h("h2", { text: t("flows_detail.templates_title") }),
            h("p", { class: "tenue", style: "margin:4px 0 0", text: t("flows_detail.templates_text") }))),
        h("div", { class: "plantillas flujos-plantillas-compactas" },
          Object.entries(MODOS).map(([id, m]) => h("button", {
            type: "button",
            class: `plantilla tono-${m.tono}`,
            onclick: () => openEditor(null, { modo: id }),
          },
            h("span", { class: "plantilla-icono" }, flowIcon(m.icono)),
            h("b", { text: m.titulo }),
            h("span", { class: "tenue", text: m.texto }),
            h("span", { class: "plantilla-ir" }, t("flows_detail.use"), flowIcon("flecha"))))),
        h("div", { class: "banda acento otras-formas" },
          flowIcon("pedido"),
          h("span", { class: "espacio", text: t("flows_detail.convert") }),
          button(t("flows_detail.from_project"), async () => {
            const id = await desdeProyecto();
            if (id) { viewState.seleccionado = id; reload(); }
          }, { class: "pequeno" }),
          button(t("flows_detail.go_projects"), () => go("proyectos"), { class: "pequeno fantasma" }))));
  }

  function renderDetail(g) {
    if (!g) { renderTemplates(); return; }
    const mode = MODOS[g.flujo?.modo] || MODOS.manual;
    const { timeline, extras } = pipelineVisual(g);
    clear(rightNode,
      h("div", { class: `flujos-detalle-scroll tono-${mode.tono}` },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", { class: "flujos-detalle-fila1" },
            h("div", { class: "flujos-detalle-titulo" },
              h("h2", { text: g.nombre }),
              h("span", { class: `insignia flujos-modo-badge tono-${mode.tono}` }, flowIcon(mode.icono), mode.titulo),
              h("span", { class: "tenue meta-flujo", text: `${systemsText(g.sistemas.length)}${g.actualizado ? ` \u00B7 ${formatDate(g.actualizado)}` : ""}` })),
            h("div", { class: "fila flujos-detalle-acciones" },
              button(t("flows_detail.apply_projects"), () => apply(g, titles), { class: "primario pequeno", icono: "flecha" }),
              button(t("flows_list.edit"), () => openEditor(g), { class: "pequeno", icono: "editar" }),
              h("button", {
                type: "button",
                class: "boton fantasma pequeno solo-icono",
                title: t("flows_detail.more_options"),
                "aria-label": t("flows_detail.more_options"),
                "aria-haspopup": "menu",
                onclick: (e) => menu(e.currentTarget, flowOptions(g)),
              }, icon("puntos")))),
          g.descripcion ? h("p", { class: "tenue flujos-detalle-desc", text: g.descripcion }) : null),
        h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", text: t("flows_detail.journey") }),
          timeline),
        extras.length ? h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", text: t("flows_detail.others", { count: extras.length }) }),
          h("div", { class: "fila etiquetas-sistemas" },
            extras.map((id) => h("button", {
              type: "button",
              class: "proyecto-sistema-chip",
              title: t("flows_detail.open_in_editor", { name: systemName(id) }),
              onclick: () => go("editor", { sistema: id }),
            }, icon("carpeta"), h("span", { text: systemName(id) }))))) : null));
  }

  return { pintarPlantillas: renderTemplates, pintarDetalle: renderDetail };
}
