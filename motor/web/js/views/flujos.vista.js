// Flujos guardados: workspace Master-Detail (vista principal).

import { obtener, enviar, catalogo } from "../api.js";
import { h, vaciar, boton, avisar, icono } from "../ui.js";
import { MODOS } from "../flujo.js";
import { estado, guardarPreferencia } from "./flujos.preferencias.js";
import { aplicar, desdeProyecto } from "./flujos.aplicar.js";
import { crearListaFlujos } from "./flujos.lista.js";
import { crearDetalleFlujos } from "./flujos.detalle.js";
import { pintarEditorEnLinea } from "./flujos.editor.js";

export async function vista(_params, { ir, recargar }) {
  const [guardados, cat] = await Promise.all([obtener("/api/flujos"), catalogo(true)]);
  const todosMeta = new Map((cat || []).map((m) => [m.id, m]));
  const titulos = (cat || []).map((m) => ({
    id: m.id,
    titulo: m.titulo || m.id,
    descripcion: m.descripcion || "",
    familia: m.familia || "",
  }));
  const metaSistema = (id) => todosMeta.get(id) || { id, titulo: id, descripcion: "", familia: "" };
  const nombreSistema = (id) => metaSistema(id).titulo || id;

  let panelModo = guardados.length ? "detalle" : "plantillas";
  let borrador = null;

  if (guardados.length) {
    if (!estado.seleccionado || !guardados.some((g) => g.id === estado.seleccionado)) {
      estado.seleccionado = guardados[0].id;
    }
  } else {
    estado.seleccionado = "";
  }

  const importar = () => new Promise((resolver) => {
    const entrada = h("input", { type: "file", accept: ".json,application/json", hidden: true });
    entrada.addEventListener("change", async () => {
      try {
        const datos = JSON.parse(await entrada.files[0].text());
        const id = await enviar("/api/flujos/importar", { datos });
        if (id) estado.seleccionado = id;
        avisar("Flujo importado");
        recargar();
      } catch (e) {
        avisar(e instanceof SyntaxError ? "Ese archivo no es un flujo guardado válido." : e.message, "mal");
      }
      entrada.remove();
      resolver();
    });
    document.body.append(entrada);
    entrada.click();
  });

  const derechaNodo = h("section", { class: "flujos-detalle-panel", "aria-label": "Detalle y editor de flujo" });

  let pintarLista = () => {};
  let pintarDetalle = () => {};
  let pintarPlantillas = () => {};
  let pintarDerecha = () => {};

  function abrirEditor(g = null, { modo = null } = {}) {
    borrador = { g, modo };
    panelModo = "editar";
    pintarLista();
    pintarDerecha();
  }

  function abrirDetalle(id) {
    estado.seleccionado = id;
    panelModo = "detalle";
    borrador = null;
    pintarLista();
    pintarDerecha();
  }

  const cancelarEdicion = () => {
    borrador = null;
    panelModo = guardados.length ? "detalle" : "plantillas";
    pintarLista();
    pintarDerecha();
  };

  const editorCtx = { derechaNodo, titulos, metaSistema, guardados, cancelarEdicion, recargar };

  const lista = crearListaFlujos({
    guardados, nombreSistema, titulos, aplicar,
    getPanelModo: () => panelModo,
    abrirDetalle, abrirEditor, recargar,
  });
  ({ pintarLista } = lista);

  const detalle = crearDetalleFlujos({
    guardados, titulos, metaSistema, nombreSistema,
    derechaNodo, estado, aplicar, abrirEditor, ir, recargar,
    opcionesFlujo: lista.opcionesFlujo,
  });
  ({ pintarDetalle, pintarPlantillas } = detalle);

  pintarDerecha = () => {
    if (panelModo === "editar") {
      pintarEditorEnLinea(editorCtx, borrador?.g || null, borrador?.modo || null);
      return;
    }
    if (!guardados.length || panelModo === "plantillas") {
      pintarPlantillas();
      return;
    }
    const g = guardados.find((x) => x.id === estado.seleccionado) || guardados[0];
    if (g) estado.seleccionado = g.id;
    pintarDetalle(g);
  };

  const buscador = h("input", {
    type: "search",
    class: "flujos-buscar",
    value: estado.texto,
    placeholder: "Buscar flujo o sistema…",
    "aria-label": "Buscar flujos",
  });
  const orden = h("select", { class: "flujos-orden", "aria-label": "Ordenar flujos" },
    [["nombre", "Orden: A–Z"], ["recientes", "Recientes"], ["sistemas", "Más sistemas"]]
      .map(([v, t]) => h("option", { value: v, texto: t, selected: estado.orden === v })));

  let cuerpo;
  const btnAlternarLista = h("button", {
    type: "button",
    class: `boton pequeno solo-icono flujos-toggle-lista${estado.listaColapsada ? " colapsada" : ""}`,
    title: estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos",
    "aria-label": estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos",
    "aria-expanded": String(!estado.listaColapsada),
    onclick: () => alternarLista(!estado.listaColapsada),
  }, icono("plegar"));

  function alternarLista(colapsar) {
    estado.listaColapsada = Boolean(colapsar);
    guardarPreferencia("lista-colapsada", estado.listaColapsada ? "1" : "0");
    cuerpo?.classList.toggle("lista-colapsada", estado.listaColapsada);
    btnAlternarLista.classList.toggle("colapsada", estado.listaColapsada);
    const lbl = estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos";
    btnAlternarLista.title = lbl;
    btnAlternarLista.setAttribute("aria-label", lbl);
    btnAlternarLista.setAttribute("aria-expanded", String(!estado.listaColapsada));
  }

  const barraSuperior = h("div", { class: "flujos-cabecera-compacta" },
    h("div", { class: "flujos-barra-izq" }, btnAlternarLista, buscador, orden),
    h("div", { class: "flujos-barra-der" },
      boton("Desde proyecto", async () => {
        const id = await desdeProyecto();
        if (id) { estado.seleccionado = id; recargar(); }
      }, { clase: "pequeno", icono: "proyectos", titulo: "Copiar los sistemas y la forma de trabajar de un proyecto" }),
      boton("Importar", importar, { clase: "pequeno", icono: "subir", titulo: "Importar flujo (.json)" }),
      boton("Nuevo flujo", () => abrirEditor(null), { clase: "primario pequeno", icono: "mas" })));

  const barraFiltros = h("div", { class: "flujos-filtros-fila" });
  const cuenta = (modo) => guardados.filter((g) => !modo || (g.flujo?.modo || "manual") === modo).length;
  function pintarFiltros() {
    const items = [["", "Todos"], ...Object.entries(MODOS).map(([id, m]) => [id, m.titulo])]
      .filter(([id]) => !id || cuenta(id));
    vaciar(barraFiltros,
      h("div", { class: "proyectos-pildoras", role: "radiogroup", "aria-label": "Filtrar por modo" },
        ...items.map(([id, label]) => h("button", {
          type: "button",
          class: "proyecto-pildora",
          role: "radio",
          "aria-pressed": String(estado.modo === id),
          "aria-checked": String(estado.modo === id),
          onclick: () => { estado.modo = id; pintarFiltros(); pintarLista(); },
        }, h("span", { texto: label }), h("span", { class: "proyecto-pildora-num", texto: String(cuenta(id)) })))),
      (estado.texto || estado.modo)
        ? h("button", { type: "button", class: "enlace", texto: "Limpiar", onclick: () => {
          estado.texto = ""; estado.modo = ""; buscador.value = ""; pintarFiltros(); pintarLista();
        } })
        : null);
  }

  buscador.addEventListener("input", () => { estado.texto = buscador.value; pintarFiltros(); pintarLista(); });
  orden.addEventListener("change", () => { estado.orden = orden.value; guardarPreferencia("orden", orden.value); pintarLista(); });

  pintarFiltros();
  pintarLista();
  pintarDerecha();

  cuerpo = h("div", { class: `flujos-workspace${estado.listaColapsada ? " lista-colapsada" : ""}` },
    h("aside", { class: "flujos-lista-panel", "aria-label": "Lista de flujos" },
      barraFiltros,
      lista.listaNodo),
    derechaNodo);

  return h("div", { class: "vista-flujos" }, barraSuperior, cuerpo);
}