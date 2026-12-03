// Editor: barra de contexto (proyecto / sistema) + modo Editar | Revisar.

import { obtener, nombreDe, catalogo } from "../api.js";
import { h, vaciar } from "../ui.js";
import { t } from "../i18n/index.js";
import {
  montarWorkspace, leerContexto, guardarContexto, opcionesSistemas, parseValorSistema,
} from "./agents-live.js";
import { montarRevision } from "./review.js";

export async function vista(params, { ir }) {
  const [lista, cat] = await Promise.all([
    obtener("/api/projects"),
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
  let modoVista = params.vista === "revisar" ? "revisar" : "editar";
  let archivoInicial = params.archivo || "";

  let workspaceActivo = null;
  const zonaIde = h("div", { class: "agentes-ide" });
  const selProyecto = h("select", { "aria-label": t("editor.project_aria"), class: "agentes-sel" });
  const selSistema = h("select", { "aria-label": t("editor.system_aria"), class: "agentes-sel" });
  const metaSistema = h("span", { class: "agentes-contexto-meta", texto: "" });
  const switchModo = h("div", { class: "segmentado editor-modo-switch", role: "group", "aria-label": t("editor.mode_aria"), hidden: true });

  function pintarSwitch(mostrar) {
    switchModo.hidden = !mostrar;
    if (!mostrar) return;
    vaciar(switchModo,
      ...[["editar", t("editor.mode.edit")], ["revisar", t("editor.mode.review")]].map(([m, label]) => h("button", {
        type: "button",
        class: "segmento",
        "aria-pressed": String(modoVista === m),
        onclick: () => {
          if (modoVista === m) return;
          modoVista = m;
          pintarSwitch(true);
          montarIde();
        },
      }, label)));
  }

  vaciar(selProyecto,
    h("option", { value: "", texto: t("editor.local_only") }),
    ...existentes.map((p) => h("option", {
      value: p.ruta,
      texto: p.nombre || nombreDe(p.ruta),
      selected: ctx.repo === p.ruta,
    })));

  function actualizarMeta() {
    const valor = selSistema.value || "";
    if (!valor) {
      metaSistema.textContent = "Elige un sistema para editarlo o revisarlo";
      metaSistema.dataset.modo = "";
      pintarSwitch(false);
      return;
    }
    const { modo } = parseValorSistema(valor);
    if (modo === "instalado") {
      metaSistema.textContent = "Instalado · solo lectura";
      metaSistema.dataset.modo = "instalado";
      modoVista = "editar";
      pintarSwitch(false);
    } else {
      metaSistema.textContent = modoVista === "revisar" ? "Revisión · notas y resaltados" : "Local · editable · espejo en vivo";
      metaSistema.dataset.modo = "local";
      pintarSwitch(true);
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
      let ws;
      if (id && modo !== "instalado" && modoVista === "revisar") {
        ws = await montarRevision({ sistemaId: id, archivo: archivoInicial });
        archivoInicial = "";
      } else {
        ws = await montarWorkspace({
          repo: modo === "instalado" ? (repoSis || repo) : "",
          sistemaId: id,
          modo: modo || (id ? "local" : ""),
          ir,
        });
      }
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
    h("div", { class: "agentes-contexto-lado" }, switchModo, metaSistema));

  const principal = h("div", { class: "agentes-principal" }, contexto, zonaIde);
  const raiz = h("div", { class: "agentes-workspace" }, principal);

  raiz.addEventListener("DOMNodeRemovedFromDocument", () => workspaceActivo?.parar?.(), { once: true });

  await montarIde();
  return raiz;
}
