// Inline editor of a flow (right panel).

import { post } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { flowIcon, MODOS, EMPTY_FLOW } from "../flow.js";
import { FAMILIAS, estado as viewState, sistemasTexto as systemsText } from "./flows.preferences.js";
import { t } from "../i18n/index.js";

export function pintarEditorEnLinea(ctx, g, modoInicial) {
  const { derechaNodo: rightNode, titulos: titles, metaSistema: systemMeta, guardados: saved, cancelarEdicion: cancelEditing, recargar: reload } = ctx;
  const data = g ? structuredClone(g) : { nombre: "", descripcion: "", sistemas: [], flujo: { ...EMPTY_FLOW, ...(modoInicial ? { modo: modoInicial } : {}) } };
  const name = h("input", { type: "text", value: data.nombre, placeholder: t("flows_editor.name_placeholder"), "aria-label": t("flows.from.name_aria") });
  const description = h("textarea", {
    rows: 2,
    class: "flujos-desc-area",
    placeholder: t("flows_editor.desc_placeholder"),
    "aria-label": t("flows.from.desc_aria"),
  });
  description.value = data.descripcion || "";
  if (!g && modoInicial) name.value = t("flows_editor.new_name", { mode: MODOS[modoInicial].titulo.toLowerCase() });

  const flow = { ...EMPTY_FLOW, ...(data.flujo || {}) };
  flow.secuencia = [...(flow.secuencia || [])];
  flow.leer_por_defecto = [...(flow.leer_por_defecto || [])];
  const picked = new Set(data.sistemas || []);
  if (flow.trabajar_con) picked.add(flow.trabajar_con);
  flow.secuencia.forEach((id) => picked.add(id));
  flow.leer_por_defecto.forEach((id) => picked.add(id));

  const modeSelector = h("div", { class: "flujos-modos-fila", role: "radiogroup", "aria-label": t("flows_editor.way_aria") });
  const journeyZone = h("div", { class: "flujos-builder-recorrido" });
  const journeyCount = h("span", { class: "insignia acento" });

  const families = [...new Set(titles.map((x) => x.familia).filter(Boolean))].sort();
  let family = "";
  const filter = h("input", { type: "search", class: "flujos-cat-buscar", placeholder: t("flows_editor.search"), "aria-label": t("flows_editor.search_aria") });
  const familyChips = h("div", { class: "proyectos-pildoras" });
  const catalogList = h("div", { class: "flujos-catalogo-lista", role: "list" });

  function syncFlowOnModeChange(newMode) {
    flow.modo = newMode;
    const all = [...picked];
    if (newMode === "secuencia") {
      flow.secuencia = [...flow.secuencia.filter((id) => picked.has(id)), ...all.filter((id) => !flow.secuencia.includes(id))];
    } else if (newMode === "trabajar_con") {
      if (!flow.trabajar_con || !picked.has(flow.trabajar_con)) {
        flow.trabajar_con = all[0] || null;
      }
      flow.leer_por_defecto = all.filter((id) => id !== flow.trabajar_con);
    } else if (newMode === "leer_por_defecto") {
      flow.leer_por_defecto = [...all];
    }
  }

  function addSystem(id) {
    picked.add(id);
    if (flow.modo === "secuencia") {
      if (!flow.secuencia.includes(id)) flow.secuencia.push(id);
    } else if (flow.modo === "trabajar_con") {
      if (!flow.trabajar_con) flow.trabajar_con = id;
      else if (flow.trabajar_con !== id && !flow.leer_por_defecto.includes(id)) flow.leer_por_defecto.push(id);
    } else if (flow.modo === "leer_por_defecto") {
      if (!flow.leer_por_defecto.includes(id)) flow.leer_por_defecto.push(id);
    }
    renderCatalog();
    renderJourney();
  }

  function removeSystem(id) {
    picked.delete(id);
    flow.secuencia = flow.secuencia.filter((x) => x !== id);
    flow.leer_por_defecto = flow.leer_por_defecto.filter((x) => x !== id);
    if (flow.trabajar_con === id) {
      flow.trabajar_con = flow.leer_por_defecto.shift() || [...picked][0] || null;
    }
    renderCatalog();
    renderJourney();
  }

  function makeBase(id) {
    const previous = flow.trabajar_con;
    flow.trabajar_con = id;
    flow.leer_por_defecto = flow.leer_por_defecto.filter((x) => x !== id);
    if (previous && previous !== id && picked.has(previous) && !flow.leer_por_defecto.includes(previous)) {
      flow.leer_por_defecto.unshift(previous);
    }
    renderJourney();
  }

  function renderModeSelector() {
    clear(modeSelector,
      ...Object.entries(MODOS).map(([id, m]) => h("button", {
        type: "button",
        role: "radio",
        class: `flujo-modo-opcion tono-${m.tono}`,
        "aria-checked": String(flow.modo === id),
        title: m.texto,
        onclick: () => {
          syncFlowOnModeChange(id);
          renderModeSelector();
          renderJourney();
        },
      },
        h("span", { class: "flujo-modo-op-ico" }, flowIcon(m.icono)),
        h("span", { class: "flujo-modo-op-txt" },
          h("b", { text: m.titulo }),
          h("small", { text: m.ejemplo || m.texto })))));
  }

  function renderFamilyChips() {
    clear(familyChips,
      [["", t("projects.filter.all")], ...families.map((f) => [f, t(FAMILIAS[f]) || f])].map(([id, label]) => h("button", {
        type: "button",
        class: "proyecto-pildora",
        "aria-pressed": String(family === id),
        onclick: () => { family = id; renderFamilyChips(); renderCatalog(); },
      }, label)));
  }

  function renderCatalog() {
    const q = filter.value.trim().toLowerCase();
    const visible = titles.filter((p) => (!family || p.familia === family)
      && (!q || `${p.titulo} ${p.id} ${p.descripcion}`.toLowerCase().includes(q)));
    clear(catalogList, visible.length ? visible.map((p) => {
      const inFlow = picked.has(p.id);
      return h("button", {
        type: "button",
        class: `flujo-cat-item${inFlow ? " incluido" : ""}`,
        role: "listitem",
        onclick: () => (inFlow ? removeSystem(p.id) : addSystem(p.id)),
      },
        h("span", { class: "flujo-cat-marca", "aria-hidden": "true" }, inFlow ? flowIcon("resultado") : flowIcon("mas")),
        h("div", { class: "flujo-cat-info" },
          h("strong", { text: p.titulo }),
          p.familia ? h("span", { class: "flujo-paso-fam", text: t(FAMILIAS[p.familia]) || p.familia }) : null));
    }) : h("p", { class: "tenue", style: "padding:12px;margin:0", text: t("flows_editor.no_match") }));
  }

  let draggedIdx = null;
  function renderJourney() {
    const mode = MODOS[flow.modo] || MODOS.manual;
    journeyCount.textContent = systemsText(picked.size);
    journeyZone.className = `flujos-builder-recorrido tono-${mode.tono}`;

    let items = [];
    if (flow.modo === "secuencia") {
      const list = [...flow.secuencia.filter((id) => picked.has(id)), ...[...picked].filter((id) => !flow.secuencia.includes(id))];
      flow.secuencia = list;
      items = list.map((id, i) => {
        const m = systemMeta(id);
        const moveBy = (d) => {
          const j = i + d;
          [flow.secuencia[i], flow.secuencia[j]] = [flow.secuencia[j], flow.secuencia[i]];
          renderJourney();
        };
        const row = h("div", { class: "flujo-paso-item editable", draggable: true },
          h("span", { class: "asa", title: t("flow.editor.drag_hint"), "aria-hidden": "true" }, icon("asa")),
          h("span", { class: "flujo-paso-marca numerado", text: String(i + 1) }),
          h("div", { class: "flujo-paso-info" },
            h("div", { class: "flujo-paso-cabeza" },
              h("strong", { class: "flujo-paso-titulo", text: m.titulo || id }),
              m.familia ? h("span", { class: "flujo-paso-fam", text: t(FAMILIAS[m.familia]) || m.familia }) : null)),
          h("div", { class: "flujo-paso-controles" },
            h("button", { type: "button", class: "boton fantasma pequeno solo-icono", disabled: i === 0, title: t("flow.editor.move_up_title"), "aria-label": t("flow.editor.move_up_aria"), onclick: () => moveBy(-1) }, "\u2191"),
            h("button", { type: "button", class: "boton fantasma pequeno solo-icono", disabled: i === list.length - 1, title: t("flow.editor.move_down_title"), "aria-label": t("flow.editor.move_down_aria"), onclick: () => moveBy(1) }, "\u2193"),
            h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: t("flows_editor.remove_from_flow"), "aria-label": t("flow.editor.remove_title"), onclick: () => removeSystem(id) }, icon("cerrar"))));
        row.addEventListener("dragstart", () => { draggedIdx = i; row.classList.add("arrastrando"); });
        row.addEventListener("dragend", () => { draggedIdx = null; row.classList.remove("arrastrando"); });
        row.addEventListener("dragover", (e) => { e.preventDefault(); row.classList.add("destino"); });
        row.addEventListener("dragleave", () => row.classList.remove("destino"));
        row.addEventListener("drop", (e) => {
          e.preventDefault();
          row.classList.remove("destino");
          if (draggedIdx === null || draggedIdx === i) return;
          const [moved] = flow.secuencia.splice(draggedIdx, 1);
          flow.secuencia.splice(i, 0, moved);
          renderJourney();
        });
        return row;
      });
    } else if (flow.modo === "trabajar_con") {
      const ordered = [];
      if (flow.trabajar_con && picked.has(flow.trabajar_con)) ordered.push(flow.trabajar_con);
      for (const id of picked) if (!ordered.includes(id)) ordered.push(id);
      items = ordered.map((id) => {
        const isBase = flow.trabajar_con === id;
        const m = systemMeta(id);
        return h("div", { class: `flujo-paso-item editable${isBase ? " destacado" : ""}` },
          h("span", { class: "flujo-paso-marca" }, flowIcon(isBase ? "ancla" : "ojo")),
          h("div", { class: "flujo-paso-info" },
            h("div", { class: "flujo-paso-cabeza" },
              h("strong", { class: "flujo-paso-titulo", text: m.titulo || id }),
              h("span", { class: `flujo-paso-rol${isBase ? " principal" : ""}`, text: isBase ? t("flow.editor.base_aria") : t("flows_detail.context") }))),
          h("div", { class: "flujo-paso-controles" },
            !isBase ? h("button", { type: "button", class: "boton fantasma pequeno", title: t("flows_editor.make_base_title"), onclick: () => makeBase(id) }, t("flows_editor.make_base")) : null,
            h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: t("flows_editor.remove_from_flow"), "aria-label": t("flow.editor.remove_title"), onclick: () => removeSystem(id) }, icon("cerrar"))));
      });
    } else {
      const label = flow.modo === "leer_por_defecto" ? t("flows_detail.present") : t("flows_detail.on_demand");
      const ic = flow.modo === "leer_por_defecto" ? "ojo" : "";
      items = [...picked].map((id) => {
        const m = systemMeta(id);
        return h("div", { class: "flujo-paso-item editable" },
          h("span", { class: "flujo-paso-marca" }, ic ? flowIcon(ic) : icon("carpeta")),
          h("div", { class: "flujo-paso-info" },
            h("div", { class: "flujo-paso-cabeza" },
              h("strong", { class: "flujo-paso-titulo", text: m.titulo || id }),
              h("span", { class: "flujo-paso-rol", text: label }))),
          h("div", { class: "flujo-paso-controles" },
            h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: t("flows_editor.remove_from_flow"), "aria-label": t("flow.editor.remove_title"), onclick: () => removeSystem(id) }, icon("cerrar"))));
      });
    }

    clear(journeyZone,
      h("div", { class: "flujo-timeline" },
        h("div", { class: "flujo-extremo inicio" },
          h("span", { class: "flujo-extremo-icono" }, flowIcon("pedido")),
          h("div", { class: "flujo-extremo-texto" },
            h("b", { text: t("flow.diagram.you") }),
            h("span", { class: "tenue", text: mode.texto }))),
        items.length
          ? h("div", { class: "flujo-timeline-pasos" }, ...items)
          : h("div", { class: "flujo-timeline-vacio tenue", text: t("flows_editor.empty_hint") }),
        h("div", { class: "flujo-extremo fin" },
          h("span", { class: "flujo-extremo-icono" }, flowIcon("resultado")),
          h("div", { class: "flujo-extremo-texto" },
            h("b", { text: t("flow.diagram.result") })))));
  }

  filter.addEventListener("input", renderCatalog);
  renderModeSelector();
  renderFamilyChips();
  renderCatalog();
  renderJourney();

  const save = async () => {
    if (!name.value.trim()) { notify(t("flows.from.need_name"), "mal"); name.focus(); return; }
    const finalSystems = [...picked];
    const finalFlow = {
      ...EMPTY_FLOW,
      ...flow,
      secuencia: flow.modo === "secuencia" ? flow.secuencia.filter((id) => picked.has(id)) : [],
      trabajar_con: flow.modo === "trabajar_con" && picked.has(flow.trabajar_con) ? flow.trabajar_con : null,
      leer_por_defecto: (flow.modo === "leer_por_defecto" || flow.modo === "trabajar_con")
        ? finalSystems.filter((id) => id !== flow.trabajar_con)
        : [],
    };
    const id = await post("/api/flows/save", {
      flujo: {
        id: g?.id,
        nombre: name.value.trim(),
        descripcion: description.value.trim(),
        sistemas: finalSystems,
        flujo: finalFlow,
      },
    });
    if (id) viewState.seleccionado = id;
    notify(g ? t("flows_editor.updated") : t("flows.from.created"));
    reload();
  };

  clear(rightNode,
    h("div", { class: "flujos-detalle-scroll flujos-editor-una-pantalla" },
      h("div", { class: "flujos-detalle-cabeza" },
        h("div", { class: "flujos-detalle-fila1" },
          h("h2", { text: g ? t("flows_editor.edit_title", { name: g.nombre }) : t("flows_editor.new_title") }),
          h("div", { class: "fila flujos-detalle-acciones" },
            button(t("common.cancel"), cancelEditing, { class: "fantasma pequeno" }),
            button(t("flows_editor.save_flow"), save, { class: "primario pequeno", icono: "check" })))),
      h("div", { class: "flujos-editor-campos" },
        h("label", { class: "campo" }, t("flow_tab.name"), name),
        h("label", { class: "campo" }, t("flow_tab.description"), description)),
      h("div", { class: "flujos-bloque" },
        h("h3", { class: "flujos-bloque-titulo", text: t("flows_editor.way_title") }),
        modeSelector),
      h("div", { class: "flujos-builder" },
        h("div", { class: "flujos-builder-col" },
          h("div", { class: "fila separada" },
            h("h3", { class: "flujos-bloque-titulo", text: t("flows_editor.catalog", { count: titles.length }) })),
          filter,
          familyChips,
          catalogList),
        h("div", { class: "flujos-builder-col" },
          h("div", { class: "fila separada" },
            h("h3", { class: "flujos-bloque-titulo", text: flow.modo === "secuencia" ? t("flows_editor.journey_drag") : t("flows_editor.journey") }),
            journeyCount),
          journeyZone))));
  name.focus();
}
