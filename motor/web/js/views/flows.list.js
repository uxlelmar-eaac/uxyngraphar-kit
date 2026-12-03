// Panel izquierdo (master): lista de flujos guardados.

import { obtener, enviar } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, vaciar, boton, confirmar, avisar, descargarJSON, icono, menu } from "../ui.js";
import { MODOS } from "../flow.js";
import { estado, sistemasTexto } from "./flows.preferences.js";

export function crearListaFlujos(ctx) {
  const {
    guardados, nombreSistema, titulos, aplicar,
    getPanelModo, abrirDetalle, abrirEditor, recargar,
  } = ctx;

  const listaNodo = h("div", { class: "flujos-lista-scroll", role: "list" });
  const textoDe = (g) => [g.nombre, g.descripcion, ...g.sistemas.map(nombreSistema), MODOS[g.flujo?.modo]?.titulo].join(" ").toLowerCase();

  const opcionesFlujo = (g) => [
    { texto: "Aplicar a proyectos…", icono: "flecha", accion: () => aplicar(g, titulos) },
    { texto: "Editar", icono: "editar", accion: () => abrirEditor(g) },
    { texto: "Duplicar", icono: "copiar", accion: async () => {
      const id = await enviar("/api/flows/duplicate", { id: g.id });
      if (id) estado.seleccionado = id;
      avisar("Flujo duplicado");
      recargar();
    } },
    { texto: "Exportar (.json)", icono: "descargar", accion: async () => descargarJSON(`${g.id}.uxyngraphar-flow.json`, await obtener("/api/flows/export", { id: g.id })) },
    "-",
    { texto: "Borrar…", icono: "basura", peligro: true, accion: async () => {
      if (!(await confirmar({ titulo: `Borrar «${g.nombre}»`, texto: "Se borra de tu biblioteca. Los proyectos donde ya lo aplicaste no cambian.", si: "Borrar", peligro: true }))) return;
      await enviar("/api/flows/delete", { id: g.id });
      if (estado.seleccionado === g.id) estado.seleccionado = "";
      avisar("Flujo borrado");
      recargar();
    } },
  ];

  function filaFlujo(g) {
    const modo = MODOS[g.flujo?.modo] || MODOS.manual;
    const activo = getPanelModo() === "detalle" && estado.seleccionado === g.id;
    const btnMenu = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: `Opciones de ${g.nombre}`,
      "aria-label": `Opciones de ${g.nombre}`,
      "aria-haspopup": "menu",
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, opcionesFlujo(g)); },
    }, icono("puntos"));

    return h("article", {
      class: `flujo-fila tono-${modo.tono}${activo ? " activo" : ""}`,
      role: "listitem",
      onclick: () => abrirDetalle(g.id),
    },
      h("span", { class: "flujo-fila-punto", title: modo.titulo, "aria-hidden": "true" }),
      h("div", { class: "flujo-fila-centro" },
        h("strong", { class: "flujo-fila-nombre", texto: g.nombre }),
        h("div", { class: "flujo-fila-meta" },
          h("span", { class: "flujo-fila-modo", texto: modo.titulo }),
          h("span", { class: "proyecto-meta-sep", "aria-hidden": "true", texto: "·" }),
          h("span", { texto: sistemasTexto(g.sistemas.length) }))),
      btnMenu);
  }

  function pintarLista() {
    if (!guardados.length) {
      vaciar(listaNodo,
        h("div", { class: "flujos-lista-vacia" },
          h("p", { class: "tenue", texto: "Todavía no tienes flujos guardados." }),
          boton("Crear el primero", () => abrirEditor(null), { clase: "primario pequeno", icono: "mas" })));
      return;
    }
    const t = estado.texto.trim().toLowerCase();
    const visibles = guardados.filter((g) => (!estado.modo || (g.flujo?.modo || "manual") === estado.modo) && (!t || textoDe(g).includes(t)));
    const cmp = {
      nombre: (a, b) => a.nombre.localeCompare(b.nombre, getLocale(), { sensitivity: "base" }),
      recientes: (a, b) => String(b.actualizado || "").localeCompare(String(a.actualizado || "")),
      sistemas: (a, b) => b.sistemas.length - a.sistemas.length,
    }[estado.orden] || (() => 0);
    visibles.sort(cmp);
    vaciar(listaNodo, visibles.length
      ? visibles.map(filaFlujo)
      : h("div", { class: "flujos-lista-vacia" },
        h("p", { class: "tenue", texto: "Ningún flujo coincide." })));
  }

  return { listaNodo, pintarLista, opcionesFlujo };
}