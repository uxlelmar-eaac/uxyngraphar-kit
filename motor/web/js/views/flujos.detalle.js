// Panel derecho: plantillas, detalle del flujo y visualización del recorrido.

import { h, vaciar, boton, icono, menu } from "../ui.js";
import { resumen, iconoFlujo, MODOS } from "../flujo.js";
import { FAMILIAS, fecha, sistemasTexto } from "./flujos.preferencias.js";
import { desdeProyecto } from "./flujos.aplicar.js";

export function crearDetalleFlujos(ctx) {
  const {
    guardados, titulos, metaSistema, nombreSistema,
    derechaNodo, estado, aplicar, abrirEditor, ir, recargar,
    opcionesFlujo,
  } = ctx;

  function pasoTimeline(id, { numero = null, etiqueta = "", iconoNombre = "", destacado = false } = {}) {
    const m = metaSistema(id);
    const fam = m.familia ? (FAMILIAS[m.familia] || m.familia) : "";
    return h("button", {
      type: "button",
      class: `flujo-paso-item${destacado ? " destacado" : ""}`,
      title: `Abrir «${m.titulo || id}» en Editor`,
      onclick: () => ir("editor", { sistema: id }),
    },
      h("span", { class: `flujo-paso-marca${numero ? " numerado" : ""}`, texto: numero ? String(numero) : "" },
        numero ? null : (iconoNombre ? iconoFlujo(iconoNombre) : icono("carpeta"))),
      h("div", { class: "flujo-paso-info" },
        h("div", { class: "flujo-paso-cabeza" },
          h("strong", { class: "flujo-paso-titulo", texto: m.titulo || id }),
          etiqueta ? h("span", { class: `flujo-paso-rol${destacado ? " principal" : ""}`, texto: etiqueta }) : null,
          fam ? h("span", { class: "flujo-paso-fam", texto: fam }) : null),
        m.descripcion ? h("p", { class: "flujo-paso-desc", texto: m.descripcion }) : null),
      h("span", { class: "flujo-paso-ir", "aria-hidden": "true" }, icono("editar")));
  }

  function pipelineVisual(g) {
    const f = g.flujo || {};
    const modoId = f.modo || "manual";
    const modo = MODOS[modoId] || MODOS.manual;
    const mostrados = new Set();
    const pasos = [];

    if (modoId === "secuencia" && (f.secuencia || []).length) {
      f.secuencia.forEach((id, i) => {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { numero: i + 1 }));
      });
    } else if (modoId === "trabajar_con") {
      if (f.trabajar_con) {
        mostrados.add(f.trabajar_con);
        pasos.push(pasoTimeline(f.trabajar_con, { etiqueta: "Sistema base", iconoNombre: "ancla", destacado: true }));
      }
      for (const id of (f.leer_por_defecto || [])) {
        if (!mostrados.has(id)) {
          mostrados.add(id);
          pasos.push(pasoTimeline(id, { etiqueta: "Contexto", iconoNombre: "ojo" }));
        }
      }
    } else if (modoId === "leer_por_defecto") {
      for (const id of (f.leer_por_defecto || [])) {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { etiqueta: "Presente", iconoNombre: "ojo" }));
      }
    } else {
      for (const id of (g.sistemas || [])) {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { etiqueta: "Bajo demanda" }));
      }
    }

    const extras = (g.sistemas || []).filter((id) => !mostrados.has(id));
    const subtituloModo = modoId === "secuencia"
      ? `Ejecuta ${pasos.length} paso${pasos.length === 1 ? "" : "s"} en orden estricto, uno tras otro.`
      : modoId === "trabajar_con"
        ? "Aplica siempre el sistema base y mantiene el resto como contexto."
        : (modo.texto || resumen(f, titulos));

    const timeline = h("div", { class: "flujo-timeline" },
      h("div", { class: "flujo-extremo inicio" },
        h("span", { class: "flujo-extremo-icono" }, iconoFlujo("pedido")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { texto: "Tu pedido" }),
          h("span", { class: "tenue", texto: subtituloModo }))),
      pasos.length
        ? h("div", { class: "flujo-timeline-pasos" }, ...pasos)
        : h("div", { class: "flujo-timeline-vacio tenue", texto: "Sin pasos configurados todavía. Pulsa Editar para añadir sistemas." }),
      h("div", { class: "flujo-extremo fin" },
        h("span", { class: "flujo-extremo-icono" }, iconoFlujo("resultado")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { texto: "Resultado" }),
          h("span", { class: "tenue", texto: "Entregable validado con las reglas del flujo." }))));

    return { timeline, extras };
  }

  function pintarPlantillas() {
    vaciar(derechaNodo,
      h("div", { class: "flujos-detalle-scroll" },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", {},
            h("h2", { texto: "Empieza con una plantilla" }),
            h("p", { class: "tenue", style: "margin:4px 0 0", texto: "Elige cómo quieres que trabaje el agente y marca los sistemas en un solo paso." }))),
        h("div", { class: "plantillas flujos-plantillas-compactas" },
          Object.entries(MODOS).map(([id, m]) => h("button", {
            type: "button",
            class: `plantilla tono-${m.tono}`,
            onclick: () => abrirEditor(null, { modo: id }),
          },
            h("span", { class: "plantilla-icono" }, iconoFlujo(m.icono)),
            h("b", { texto: m.titulo }),
            h("span", { class: "tenue", texto: m.texto }),
            h("span", { class: "plantilla-ir" }, "Usar", iconoFlujo("flecha"))))),
        h("div", { class: "banda acento otras-formas" },
          iconoFlujo("pedido"),
          h("span", { class: "espacio", texto: "¿Ya tienes un proyecto configurado? Conviértelo en flujo en 1 clic." }),
          boton("Desde proyecto", async () => {
            const id = await desdeProyecto();
            if (id) { estado.seleccionado = id; recargar(); }
          }, { clase: "pequeno" }),
          boton("Ir a Proyectos", () => ir("proyectos"), { clase: "pequeno fantasma" }))));
  }

  function pintarDetalle(g) {
    if (!g) { pintarPlantillas(); return; }
    const modo = MODOS[g.flujo?.modo] || MODOS.manual;
    const { timeline, extras } = pipelineVisual(g);
    vaciar(derechaNodo,
      h("div", { class: `flujos-detalle-scroll tono-${modo.tono}` },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", { class: "flujos-detalle-fila1" },
            h("div", { class: "flujos-detalle-titulo" },
              h("h2", { texto: g.nombre }),
              h("span", { class: `insignia flujos-modo-badge tono-${modo.tono}` }, iconoFlujo(modo.icono), modo.titulo),
              h("span", { class: "tenue meta-flujo", texto: `${sistemasTexto(g.sistemas.length)}${g.actualizado ? ` · ${fecha(g.actualizado)}` : ""}` })),
            h("div", { class: "fila flujos-detalle-acciones" },
              boton("Aplicar a proyectos", () => aplicar(g, titulos), { clase: "primario pequeno", icono: "flecha" }),
              boton("Editar", () => abrirEditor(g), { clase: "pequeno", icono: "editar" }),
              h("button", {
                type: "button",
                class: "boton fantasma pequeno solo-icono",
                title: "Más opciones",
                "aria-label": "Más opciones",
                "aria-haspopup": "menu",
                onclick: (e) => menu(e.currentTarget, opcionesFlujo(g)),
              }, icono("puntos")))),
          g.descripcion ? h("p", { class: "tenue flujos-detalle-desc", texto: g.descripcion }) : null),
        h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", texto: "Recorrido del agente" }),
          timeline),
        extras.length ? h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", texto: `Otros sistemas disponibles (${extras.length})` }),
          h("div", { class: "fila etiquetas-sistemas" },
            extras.map((id) => h("button", {
              type: "button",
              class: "proyecto-sistema-chip",
              title: `Abrir «${nombreSistema(id)}» en Editor`,
              onclick: () => ir("editor", { sistema: id }),
            }, icono("carpeta"), h("span", { texto: nombreSistema(id) }))))) : null));
  }

  return { pintarPlantillas, pintarDetalle };
}