// Agentes: barra de contexto + workspace en vivo + lateral de vínculos.

import { obtener, enviar, nombreDe, catalogo } from "../api.js";
import { h, vaciar, boton, avisar, dialogo, elegirVarios, icono } from "../ui.js";
import {
  montarWorkspace, leerContexto, guardarContexto, opcionesSistemas, parseValorSistema,
} from "./agentes-vivo.js";

const CLAVE_LATERAL = "uxyn-agentes-lateral-colapsado";
const CLAVE_AUSENTES = "uxyn-agentes-ausentes-abiertos";

function monograma(nombre) {
  const ruido = /^(cli|code|vs|code\)?|\(vs)$/i;
  const partes = String(nombre || "").trim().split(/[\s/]+/).filter(Boolean);
  const utiles = partes.filter((p) => !ruido.test(p.replace(/[()]/g, "")));
  const base = utiles.length ? utiles : partes;
  if (!base.length) return "?";
  if (base.length === 1) return base[0].slice(0, 2).toUpperCase();
  return (base[0][0] + base[1][0]).toUpperCase();
}

export async function vista(params, { ir, recargar }) {
  const [datos, lista, cat] = await Promise.all([
    obtener("/api/conexiones"),
    obtener("/api/proyectos"),
    catalogo(true).catch(() => []),
  ]);
  const existentes = lista.filter((p) => p.existe);
  const ctx = leerContexto();
  if (params.sistema) {
    ctx.sistema = params.sistema.startsWith("local:") || params.sistema.startsWith("inst:")
      ? params.sistema
      : `local:${params.sistema}`;
    if (params.repo) ctx.repo = params.repo;
    guardarContexto(ctx);
  }

  let workspaceActivo = null;
  const zonaIde = h("div", { class: "agentes-ide" });
  const selProyecto = h("select", { "aria-label": "Proyecto", class: "agentes-sel" });
  const selSistema = h("select", { "aria-label": "Sistema", class: "agentes-sel" });
  const metaSistema = h("span", { class: "agentes-contexto-meta", texto: "" });

  async function elegir(agente, accion) {
    const opciones = (accion === "desconectar" ? lista.filter((p) => agente.proyectos.includes(p.ruta)) : existentes)
      .map((p) => ({ valor: p.ruta, titulo: p.nombre || nombreDe(p.ruta), detalle: p.ruta }));
    const marcados = accion === "desconectar"
      ? agente.proyectos
      : opciones.map((o) => o.valor).filter((r) => !agente.proyectos.includes(r));
    if (!opciones.length) {
      avisar(accion === "conectar"
        ? "Añade antes un proyecto en Proyectos e instala algún sistema."
        : "No está conectado a ningún proyecto.", "mal");
      return;
    }
    const sel = elegirVarios(opciones, marcados);
    const elegidos = await dialogo({
      titulo: `${accion === "conectar" ? "Conectar" : "Desconectar"} ${agente.nombre}`,
      contenido: h("div", { class: "pila" },
        h("p", { class: "tenue", texto: accion === "conectar"
          ? `Se añaden las instrucciones de uxyngraphar a ${agente.instrucciones}` + (agente.mcp ? " y el MCP." : ".")
          : "Se quita uxyngraphar de su configuración. Tus sistemas no se tocan." }),
        sel.nodo),
      acciones: [{
        texto: accion === "conectar" ? "Conectar" : "Desconectar",
        clase: accion === "conectar" ? "primario" : "peligro",
        accion: () => sel.valores(),
      }],
    });
    if (!elegidos?.length) return;
    await enviar(`/api/conexiones/${accion}`, { agente: agente.id, proyectos: elegidos });
    avisar(`${agente.nombre}: ${accion === "conectar" ? "conectado" : "desconectado"}`);
    recargar();
  }

  function filaAgente(a) {
    const conectado = a.proyectos.length > 0;
    const estado = !a.detectado ? "ausente" : (conectado ? "conectado" : "listo");
    const detalle = conectado
      ? a.proyectos.map(nombreDe).join(", ")
      : (a.detectado ? "Detectado · sin vincular" : "No está en este equipo");
    const etiqueta = conectado
      ? (a.proyectos.length === 1 ? "1 proyecto" : `${a.proyectos.length} proyectos`)
      : (a.detectado ? "Listo" : "Ausente");

    const acciones = [];
    if (a.detectado) {
      acciones.push(boton(conectado ? "Añadir" : "Conectar", () => elegir(a, "conectar"), {
        clase: conectado ? "pequeno fantasma" : "pequeno",
      }));
      if (conectado) {
        acciones.push(boton("Quitar", () => elegir(a, "desconectar"), { clase: "pequeno fantasma" }));
      }
    }

    return h("article", {
      class: `agentes-fila ${estado}`,
      role: "listitem",
      "data-agente": a.id,
      title: detalle,
    },
      h("div", { class: "agentes-fila-marca", "aria-hidden": "true" },
        h("span", { class: "agentes-mono", texto: monograma(a.nombre) }),
        h("span", { class: "agentes-fila-punto" })),
      h("div", { class: "agentes-fila-cuerpo" },
        h("strong", { class: "agentes-fila-nombre", texto: a.nombre }),
        h("p", { class: "agentes-fila-detalle" },
          h("span", { class: `agentes-estado agentes-estado-${estado}`, texto: etiqueta }),
          h("span", { class: "agentes-fila-sep", "aria-hidden": "true", texto: "·" }),
          h("span", { texto: conectado
            ? a.proyectos.map(nombreDe).join(", ")
            : (a.detectado ? "sin vincular" : "no instalado") }))),
      acciones.length
        ? h("div", { class: "agentes-fila-acciones" }, ...acciones)
        : null);
  }

  function grupo(titulo, agentes, { vacio, abierto = true } = {}) {
    if (!agentes.length && !vacio) return null;
    const cuerpo = h("div", { class: "agentes-grupo-lista", role: "list" },
      agentes.length
        ? agentes.map(filaAgente)
        : h("p", { class: "agentes-grupo-vacio", texto: vacio || "Ninguno" }));
    return h("section", { class: "agentes-grupo" },
      h("header", { class: "agentes-grupo-cabeza" },
        h("h3", { class: "agentes-grupo-titulo", texto: titulo }),
        h("span", { class: "agentes-grupo-cuenta", texto: String(agentes.length) })),
      cuerpo);
  }

  let colapsado = false;
  let ausentesAbiertos = false;
  try {
    colapsado = localStorage.getItem(CLAVE_LATERAL) === "1";
    ausentesAbiertos = localStorage.getItem(CLAVE_AUSENTES) === "1";
  } catch { /* */ }
  let raiz;

  const btnPlegar = h("button", {
    type: "button",
    class: "boton pequeno fantasma agentes-lateral-plegar",
    title: "Ocultar panel de agentes",
    "aria-expanded": "true",
    "aria-controls": "agentes-lateral",
  }, icono("plegar"));

  const btnMostrar = h("button", {
    type: "button",
    class: "boton pequeno agentes-mostrar",
    title: "Mostrar agentes",
    "aria-expanded": "false",
    "aria-controls": "agentes-lateral",
  }, icono("conexiones"), h("span", { texto: "Agentes" }));

  function aplicarLateral(si) {
    colapsado = si;
    raiz?.classList.toggle("lateral-colapsado", si);
    btnPlegar.setAttribute("aria-expanded", String(!si));
    btnMostrar.setAttribute("aria-expanded", String(!si));
    try { localStorage.setItem(CLAVE_LATERAL, si ? "1" : "0"); } catch { /* */ }
  }
  btnPlegar.addEventListener("click", () => aplicarLateral(true));
  btnMostrar.addEventListener("click", () => aplicarLateral(false));

  vaciar(selProyecto,
    h("option", { value: "", texto: "Solo equipo (catálogo local)" }),
    ...existentes.map((p) => h("option", {
      value: p.ruta,
      texto: p.nombre || nombreDe(p.ruta),
      selected: ctx.repo === p.ruta,
    })));

  function actualizarMeta() {
    const valor = selSistema.value || "";
    if (!valor) {
      metaSistema.textContent = "Elige un sistema para editarlo o vigilarlo";
      metaSistema.dataset.modo = "";
      return;
    }
    const { modo } = parseValorSistema(valor);
    if (modo === "instalado") {
      metaSistema.textContent = "Instalado · solo lectura";
      metaSistema.dataset.modo = "instalado";
    } else {
      metaSistema.textContent = "Local · editable · espejo en vivo";
      metaSistema.dataset.modo = "local";
    }
  }

  async function refrescarSistemas() {
    const repo = selProyecto.value || "";
    const opts = await opcionesSistemas(repo, lista, cat);
    const preferido = ctx.sistema;
    vaciar(selSistema,
      h("option", { value: "", texto: opts.length ? "Elegir sistema…" : "No hay sistemas" }),
      ...opts.map((o) => h("option", {
        value: o.valor,
        texto: `${o.titulo} · ${o.detalle}`,
        selected: o.valor === preferido || (!preferido && false),
      })));
    if (preferido && ![...selSistema.options].some((o) => o.value === preferido)) {
      selSistema.value = "";
    } else if (preferido) {
      selSistema.value = preferido;
    }
    actualizarMeta();
  }

  async function montarIde() {
    workspaceActivo?.parar?.();
    workspaceActivo = null;
    const repo = selProyecto.value || "";
    const valor = selSistema.value || "";
    guardarContexto({ repo, sistema: valor });
    actualizarMeta();
    const { modo, id, repo: repoSis } = parseValorSistema(valor);
    vaciar(zonaIde, h("p", { class: "tenue", texto: "Cargando…" }));
    try {
      const ws = await montarWorkspace({
        repo: modo === "instalado" ? (repoSis || repo) : "",
        sistemaId: id,
        modo: modo || (id ? "local" : ""),
        ir,
      });
      workspaceActivo = ws;
      vaciar(zonaIde, ws.nodo);
    } catch (e) {
      vaciar(zonaIde, h("div", { class: "banda mal", texto: e.message || String(e) }));
    }
  }

  selProyecto.addEventListener("change", async () => {
    ctx.repo = selProyecto.value;
    ctx.sistema = "";
    guardarContexto(ctx);
    await refrescarSistemas();
    await montarIde();
  });
  selSistema.addEventListener("change", () => montarIde());

  await refrescarSistemas();

  const vinculados = datos.agentes.filter((a) => a.proyectos.length > 0);
  const disponibles = datos.agentes.filter((a) => a.detectado && !a.proyectos.length);
  const ausentes = datos.agentes.filter((a) => !a.detectado);

  const resumen = vinculados.length
    ? `${vinculados.length} vinculado${vinculados.length === 1 ? "" : "s"}`
    : (disponibles.length ? `${disponibles.length} listo${disponibles.length === 1 ? "" : "s"} para conectar` : "Ningún agente detectado");

  const detallesAusentes = h("details", { class: "agentes-ausentes" },
    h("summary", { class: "agentes-ausentes-sumario" },
      h("span", { texto: "No detectados" }),
      h("span", { class: "agentes-grupo-cuenta", texto: String(ausentes.length) })),
    h("div", { class: "agentes-grupo-lista", role: "list" }, ...ausentes.map(filaAgente)));
  if (ausentesAbiertos) detallesAusentes.open = true;
  detallesAusentes.addEventListener("toggle", () => {
    try { localStorage.setItem(CLAVE_AUSENTES, detallesAusentes.open ? "1" : "0"); } catch { /* */ }
  });

  const contexto = h("div", { class: "agentes-contexto" },
    h("div", { class: "agentes-contexto-campos" },
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", texto: "Proyecto" }),
        selProyecto),
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", texto: "Sistema" }),
        selSistema)),
    h("div", { class: "agentes-contexto-lado" },
      metaSistema,
      btnMostrar));

  const principal = h("div", { class: "agentes-principal" }, contexto, zonaIde);

  const lateral = h("aside", {
    id: "agentes-lateral",
    class: "agentes-lateral",
    "aria-label": "Agentes vinculados",
  },
    h("div", { class: "agentes-lateral-cabeza" },
      h("div", { class: "agentes-lateral-titular" },
        h("span", { class: "agentes-lateral-titulo", texto: "Agentes" }),
        h("p", { class: "agentes-lateral-sub", texto: resumen })),
      btnPlegar),
    h("div", { class: "agentes-lateral-cuerpo" },
      grupo("Vinculados", vinculados, { vacio: "Todavía no hay ninguno. Conecta uno de abajo." }),
      grupo("En este equipo", disponibles),
      ausentes.length ? detallesAusentes : null));

  raiz = h("div", { class: `agentes-workspace${colapsado ? " lateral-colapsado" : ""}` },
    principal, lateral);

  raiz.addEventListener("DOMNodeRemovedFromDocument", () => workspaceActivo?.parar?.(), { once: true });

  await montarIde();
  return raiz;
}
