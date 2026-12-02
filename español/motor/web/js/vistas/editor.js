// Editor: barra de contexto (proyecto / sistema) + workspace en vivo.

import { obtener, nombreDe, catalogo } from "../api.js";
import { h, vaciar } from "../ui.js";
import {
  montarWorkspace, leerContexto, guardarContexto, opcionesSistemas, parseValorSistema,
} from "./agentes-vivo.js";

export async function vista(params, { ir }) {
  const [lista, cat] = await Promise.all([
    obtener("/api/proyectos"),
    catalogo(true).catch(() => []),
  ]);
  const existentes = lista.filter((p) => p.existe);
  const ctx = leerContexto();
  if (params.sistema || params.repo) {
    if (params.repo !== undefined) ctx.repo = params.repo;
    if (params.sistema) {
      ctx.sistema = params.sistema.startsWith("local:") || params.sistema.startsWith("inst:")
        ? params.sistema
        : `local:${params.sistema}`;
    } else if (params.repo) {
      const proy = existentes.find((p) => p.ruta === params.repo);
      ctx.sistema = proy?.sistemas?.length ? `inst:${params.repo}:${proy.sistemas[0]}` : "";
    }
    guardarContexto(ctx);
  }

  let workspaceActivo = null;
  const zonaIde = h("div", { class: "agentes-ide" });
  const selProyecto = h("select", { "aria-label": "Proyecto", class: "agentes-sel" });
  const selSistema = h("select", { "aria-label": "Sistema", class: "agentes-sel" });
  const metaSistema = h("span", { class: "agentes-contexto-meta", texto: "" });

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

  const contexto = h("div", { class: "agentes-contexto" },
    h("div", { class: "agentes-contexto-campos" },
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", texto: "Proyecto" }),
        selProyecto),
      h("label", { class: "agentes-label" },
        h("span", { class: "agentes-label-txt", texto: "Sistema" }),
        selSistema)),
    h("div", { class: "agentes-contexto-lado" }, metaSistema));

  const principal = h("div", { class: "agentes-principal" }, contexto, zonaIde);
  const raiz = h("div", { class: "agentes-workspace" }, principal);

  raiz.addEventListener("DOMNodeRemovedFromDocument", () => workspaceActivo?.parar?.(), { once: true });

  await montarIde();
  return raiz;
}
