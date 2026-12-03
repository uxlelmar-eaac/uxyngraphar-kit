// Agentes: vínculos con agentes locales (Claude Code, Cursor, Codex, Gemini CLI, OpenCode…).

import { obtener, enviar, nombreDe } from "../api.js";
import { t } from "../i18n/index.js";
import { h, cabecera, boton, avisar, dialogo, elegirVarios } from "../ui.js";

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

export async function vista(_params, { recargar }) {
  const [datos, lista] = await Promise.all([
    obtener("/api/connections"),
    obtener("/api/projects"),
  ]);
  const existentes = lista.filter((p) => p.existe);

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

  function grupo(titulo, agentes, { vacio } = {}) {
    if (!agentes.length && !vacio) return null;
    const cuerpo = h("div", { class: "agentes-grupo-lista", role: "list" },
      agentes.length
        ? agentes.map(filaAgente)
        : h("p", { class: "agentes-grupo-vacio", texto: vacio || "Ninguno" }));
    return h("section", { class: "tarjeta agentes-grupo" },
      h("header", { class: "agentes-grupo-cabeza" },
        h("h3", { class: "agentes-grupo-titulo", texto: titulo }),
        h("span", { class: "agentes-grupo-cuenta", texto: String(agentes.length) })),
      cuerpo);
  }

  let ausentesAbiertos = false;
  try {
    ausentesAbiertos = localStorage.getItem(CLAVE_AUSENTES) === "1";
  } catch { /* */ }

  const vinculados = datos.agentes.filter((a) => a.proyectos.length > 0);
  const disponibles = datos.agentes.filter((a) => a.detectado && !a.proyectos.length);
  const ausentes = datos.agentes.filter((a) => !a.detectado);

  const resumen = vinculados.length
    ? `${vinculados.length} vinculado${vinculados.length === 1 ? "" : "s"} · conecta tus agentes locales con instrucciones y MCP.`
    : (disponibles.length
      ? `${disponibles.length} listo${disponibles.length === 1 ? "" : "s"} para conectar · conecta tus agentes locales con instrucciones y MCP.`
      : "Ningún agente detectado en este equipo.");

  const detallesAusentes = h("details", { class: "tarjeta agentes-ausentes" },
    h("summary", { class: "agentes-ausentes-sumario" },
      h("span", { texto: "No detectados" }),
      h("span", { class: "agentes-grupo-cuenta", texto: String(ausentes.length) })),
    h("div", { class: "agentes-grupo-lista", role: "list" }, ...ausentes.map(filaAgente)));
  if (ausentesAbiertos) detallesAusentes.open = true;
  detallesAusentes.addEventListener("toggle", () => {
    try { localStorage.setItem(CLAVE_AUSENTES, detallesAusentes.open ? "1" : "0"); } catch { /* */ }
  });

  return h("div", { class: "agentes-pagina" },
    cabecera(t("agents.title"), resumen),
    h("div", { class: "agentes-pagina-cuerpo" },
      grupo("Vinculados", vinculados, { vacio: "Todavía no hay ninguno. Conecta uno de abajo." }),
      grupo("En este equipo", disponibles),
      ausentes.length ? detallesAusentes : null));
}
