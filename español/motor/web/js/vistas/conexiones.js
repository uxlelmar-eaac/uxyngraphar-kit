// Agentes: franja de vínculos + workspace con editor en vivo del sistema de gobernanza.

import { obtener, enviar, nombreDe, catalogo } from "../api.js";
import { h, vaciar, boton, avisar, dialogo, elegirVarios, icono } from "../ui.js";
import {
  montarWorkspace, leerContexto, guardarContexto, opcionesSistemas, parseValorSistema,
} from "./agentes-vivo.js";

const CLAVE_LATERAL = "uxyn-agentes-lateral-colapsado";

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

  function chipAgente(a) {
    const conectado = a.proyectos.length > 0;
    const estado = !a.detectado ? "ausente" : (conectado ? "conectado" : "listo");
    return h("div", {
      class: `agentes-chip ${estado}`,
      role: "listitem",
    },
      h("div", { class: "agentes-chip-fila" },
        h("span", { class: "agentes-chip-punto", "aria-hidden": "true" }),
        h("strong", { class: "agentes-chip-nombre", texto: a.nombre })),
      h("p", { class: "tenue agentes-chip-detalle", texto: conectado
        ? a.proyectos.map(nombreDe).join(", ")
        : (a.detectado ? "Sin proyectos" : "No detectado") }),
      h("div", { class: "agentes-chip-acciones" },
        boton("Conectar", () => elegir(a, "conectar"), { clase: "pequeno primario" }),
        conectado ? boton("Quitar", () => elegir(a, "desconectar"), { clase: "pequeno" }) : null));
  }

  let colapsado = false;
  try { colapsado = localStorage.getItem(CLAVE_LATERAL) === "1"; } catch { /* */ }
  let raiz;

  const btnPlegar = h("button", {
    type: "button",
    class: "boton pequeno fantasma agentes-lateral-plegar",
    title: "Ocultar agentes",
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
  }

  async function montarIde() {
    workspaceActivo?.parar?.();
    workspaceActivo = null;
    const repo = selProyecto.value || "";
    const valor = selSistema.value || "";
    guardarContexto({ repo, sistema: valor });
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

  const contexto = h("div", { class: "agentes-contexto" },
    h("label", { class: "agentes-label" }, h("span", { texto: "Proyecto" }), selProyecto),
    h("label", { class: "agentes-label" }, h("span", { texto: "Sistema" }), selSistema),
    btnMostrar);

  const principal = h("div", { class: "agentes-principal" }, contexto, zonaIde);

  const lateral = h("aside", {
    id: "agentes-lateral",
    class: "agentes-lateral",
    "aria-label": "Agentes vinculados",
  },
    h("div", { class: "agentes-lateral-cabeza" },
      h("span", { class: "agentes-lateral-titulo", texto: "Agentes" }),
      btnPlegar),
    h("div", { class: "agentes-chips", role: "list", "aria-label": "Agentes" },
      ...datos.agentes.map(chipAgente)));

  raiz = h("div", { class: `agentes-workspace${colapsado ? " lateral-colapsado" : ""}` },
    principal, lateral);

  // Al salir de la vista, app.js vacía main; el poll se corta con isConnected.
  raiz.addEventListener("DOMNodeRemovedFromDocument", () => workspaceActivo?.parar?.(), { once: true });

  await montarIde();
  return raiz;
}
