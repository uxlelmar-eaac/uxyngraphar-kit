/** file-editor.edit - installs tabs, diffs, preview, error marks and save on the shared editor state.
 * The `s.*` members are the file-editor family state contract (set in file-editor.js). */
import { obtener, enviar } from "../api.js";
import { h, clear, button, notify, confirm } from "../ui.js";
import { markdownANodos, vistaDiferenciasCodigo, NOMBRE_LENGUAJE } from "../code-editor.js";
import { diferenciasLineas } from "./creator.js";
import { tamanoLegible, vistaBinaria, erroresPorArchivo } from "./file-editor.steps.js";
import { t } from "../i18n/index.js";

export function instalar_edicion(s) {

function abrirDiferencias(rel, antes, despues, titulo = t("fe_edit.suggestion")) {
    const clave = `diff:${rel}:${titulo}`;
    let p = s.pestanas.find((x) => x.clave === clave);
    if (!p) { p = { clave, tipo: "diff", rel, antes, despues, titulo }; s.pestanas.push(p); }
    else Object.assign(p, { antes, despues });
    s.activar(p);
  }
  s.abrirDiferencias = abrirDiferencias;

function activar(p) {
    if (s.activa !== p) s.guardarEstadoActiva();
    s.activa = p;
    s.mostrarActiva();
    s.pintarPestanas();
    s.pintarArbol();
  }
  s.activar = activar;

function mostrarActiva() {
    const p = s.activa && s.pestanas.includes(s.activa) ? s.activa : null;
    if (!p) s.activa = null;
    s.vacio.hidden = Boolean(p);
    s.editor.nodo.hidden = p?.tipo !== "archivo";
    s.zonaDiff.hidden = p?.tipo !== "diff";
    s.zonaBinaria.hidden = p?.tipo !== "binario";
    if (p?.tipo === "binario") clear(s.zonaBinaria, vistaBinaria(p.rel, p.info));
    s.selPrevia.hidden = !(p?.tipo === "archivo" && p.lenguaje === "md");
    if (p?.tipo === "archivo") {
      s.editor.fijar(p.texto, p.lenguaje);
      s.editor.restaurar(p.vista);
      const marks = {};
      for (const e of s.errores.mapa.get(p.rel) || []) if (e.linea) marks[e.linea] = (marks[e.linea] ? `${marks[e.linea]}\n` : "") + e.texto;
      s.editor.marcar(marks);
    }
    if (p?.tipo === "diff") s.pintarDiff(p);
    s.aplicarPrevia();
    s.pintarEstado();
  }
  s.mostrarActiva = mostrarActiva;

function pintarDiff(p) {
    clear(s.zonaDiff,
      h("div", { class: "fila separada ide-diff-cabeza" },
        h("div", {}, h("b", { text: `${p.titulo} \u00B7 ${p.rel}` }), h("div", { class: "tenue", text: t("fe_edit.diff_hint") })),
        h("div", { class: "fila" },
          p.despues !== null && p.despues !== undefined ? button(t("fe_edit.take_proposal"), async () => {
            const f = s.rutas.includes(p.rel) ? await s.abrirArchivo(p.rel) : null;
            if (!f) {
              await enviar("/api/catalog/file", { id: s.id, rel: p.rel, contenido: "" });
              await s.cargarLista();
              await s.abrirArchivo(p.rel);
            }
            const target = s.pestanas.find((x) => x.tipo === "archivo" && x.rel === p.rel);
            target.texto = p.despues;
            if (target.enDisco === "" && !f) target.enDisco = "";
            s.mostrarActiva();
            s.marcarSucias();
            notify(t("fe_edit.proposal_ready"));
          }, { class: "pequeno", icono: "editar" }) : null,
          s.rutas.includes(p.rel) ? button(t("fe_edit.open_file"), () => s.abrirArchivo(p.rel), { class: "pequeno" }) : null)),
      vistaDiferenciasCodigo(diferenciasLineas(p.antes || "", p.despues || "")));
  }
  s.pintarDiff = pintarDiff;

function quitarPestana(p) {
    const i = s.pestanas.indexOf(p);
    if (i < 0) return;
    s.pestanas.splice(i, 1);
    if (s.activa === p) s.activa = s.pestanas[Math.min(i, s.pestanas.length - 1)] || null;
  }
  s.quitarPestana = quitarPestana;

async function cerrar(p) {
    if (s.activa === p) s.guardarEstadoActiva();
    if (s.sucia(p) && !(await confirm({ title: t("flow_tab.unsaved_title"), text: t("fe_edit.unsaved_text", { rel: p.rel }), yes: t("fe_edit.close_without"), danger: true }))) return;
    s.quitarPestana(p);
    s.mostrarActiva();
    s.pintarPestanas();
    s.pintarArbol();
  }
  s.cerrar = cerrar;

function pintarPestanas() {
    clear(s.barraPestanas, s.pestanas.map((p) => {
      const tab = h("div", { class: `ide-pestana${p === s.activa ? " activa" : ""}${s.sucia(p) ? " sucia" : ""}${p.tipo === "diff" ? " es-diff" : ""}`, "data-clave": p.clave },
        h("button", { type: "button", role: "tab", "aria-selected": String(p === s.activa), class: "ide-pestana-nombre", title: p.tipo === "diff" ? `${p.titulo}: ${p.rel}` : p.rel,
          onclick: () => s.activar(p) },
        p.tipo === "diff" ? "\u00B1 " : "", p.rel.split("/").pop(), h("span", { class: "punto-sucio", "aria-label": t("fe_edit.unsaved"), text: s.sucia(p) ? " \u25CF" : "" })),
        h("button", { type: "button", class: "ide-pestana-cerrar", "aria-label": t("fe_edit.close_aria", { rel: p.rel }), title: t("common.close"), text: "\u00D7",
          onclick: () => s.cerrar(p).catch((e) => notify(e.message, "mal")) }));
      tab.addEventListener("auxclick", (e) => { if (e.button === 1) s.cerrar(p); });
      return tab;
    }));
    s.botonGuardarTodo.hidden = s.pestanas.filter(s.sucia).length < 2;
    s.barraPestanas.querySelector(".ide-pestana.activa")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  s.pintarPestanas = pintarPestanas;

function marcarSucias() {
    for (const el of s.barraPestanas.querySelectorAll(".ide-pestana")) {
      const p = s.pestanas.find((x) => x.clave === el.dataset.clave);
      if (!p) continue;
      el.classList.toggle("sucia", s.sucia(p));
      const dot = el.querySelector(".punto-sucio");
      if (dot) dot.textContent = s.sucia(p) ? " \u25CF" : "";
    }
    s.botonGuardarTodo.hidden = s.pestanas.filter(s.sucia).length < 2;
    const node = s.activa?.tipo === "archivo" ? s.arbol.querySelector(`[data-rel="${CSS.escape(s.activa.rel)}"] .ide-nodo-nombre`) : null;
    if (node) {
      const dot = node.querySelector(".punto-sucio");
      if (s.sucia(s.activa) && !dot) node.append(h("span", { class: "punto-sucio", title: t("fe_tree.dirty"), text: "\u25CF" }));
      if (!s.sucia(s.activa) && dot) dot.remove();
    }
    s.pintarEstado();
  }
  s.marcarSucias = marcarSucias;

function pintarEstado() {
    if (s.activa?.tipo === "binario") { clear(s.estado, h("span", { text: s.activa.rel }), h("span", { text: `${s.activa.info.tipo} \u00B7 ${tamanoLegible(s.activa.info.tamano)} \u00B7 ${t("fe_viewer.read_only")}` })); return; }
    if (s.activa?.tipo !== "archivo") { clear(s.estado, s.activa ? h("span", { text: t("fe_edit.diff_status", { rel: s.activa.rel }) }) : null); return; }
    const pos = s.editor.posicion();
    clear(s.estado,
      h("span", { text: s.activa.rel }),
      h("span", { text: t("fe_edit.line_col", { line: pos.linea, col: pos.columna, lines: pos.lineas }) }),
      h("span", { text: NOMBRE_LENGUAJE[s.activa.lenguaje] || t("fe_edit.text") }),
      s.sucia(s.activa) ? h("span", { class: "insignia nota", text: t("fe_edit.unsaved") }) : h("span", { class: "tenue", text: t("fe_edit.saved") }),
      s.activa.nota ? h("span", { class: "aviso-linea", text: s.activa.nota }) : null);
  }
  s.pintarEstado = pintarEstado;

function programarPrevia() { clearTimeout(s.temporizadorPrevia); s.temporizadorPrevia = setTimeout(s.pintarPrevia, 180); }
  s.programarPrevia = programarPrevia;

function pintarPrevia() { if (!s.previa.hidden && s.activa?.tipo === "archivo") clear(s.previa, markdownANodos(s.editor.valor())); }
  s.pintarPrevia = pintarPrevia;

function aplicarPrevia() {
    const md = s.activa?.tipo === "archivo" && s.activa.lenguaje === "md";
    const mode = md ? s.modoPrevia : "editor";
    s.trabajo.dataset.previa = mode;
    s.previa.hidden = mode === "editor";
    s.divPrevia.hidden = mode !== "dividido";
    if (mode === "previa") s.editor.nodo.hidden = true;
    s.pintarPrevia();
  }
  s.aplicarPrevia = aplicarPrevia;

async function refrescarErrores(validacion) {
    let p = null;
    try { p = await obtener("/api/catalog/pending", { id: s.id }); } catch { p = { errores: validacion || [], marcadores: [] }; }
    s.errores = erroresPorArchivo(p, s.rutas);
    const total = [...s.errores.mapa.values()].reduce((n, l) => n + l.length, 0) + s.errores.generales.length;
    clear(s.problemas,
      h("summary", {}, total ? t("fe_edit.problems", { count: total }) : t("fe_edit.no_problems")),
      h("ul", { class: "lista ide-problemas-lista" },
        [...s.errores.mapa.entries()].flatMap(([rel, list]) => list.map((e) => h("li", {},
          h("button", { type: "button", class: "enlace", text: `${rel}${e.linea ? `:${e.linea}` : ""}`,
            onclick: () => s.abrirArchivo(rel, { linea: e.linea }).catch((x) => notify(x.message, "mal")) }), " ", e.texto))),
        s.errores.generales.map((e) => h("li", { text: e }))));
    s.problemas.hidden = false;
    if (s.activa?.tipo === "archivo") {
      const marks = {};
      for (const e of s.errores.mapa.get(s.activa.rel) || []) if (e.linea) marks[e.linea] = (marks[e.linea] ? `${marks[e.linea]}\n` : "") + e.texto;
      s.editor.marcar(marks);
    }
    s.pintarArbol();
  }
  s.refrescarErrores = refrescarErrores;

async function guardar(p = s.activa) {
    if (!p || p.tipo !== "archivo") return notify(t("fe_edit.open_first"), "mal");
    if (p === s.activa) p.texto = s.editor.valor();
    const r = await enviar("/api/catalog/file", { id: s.id, rel: p.rel, contenido: p.texto });
    const notSaved = (r.errores || []).some((e) => String(e).startsWith("no guardado"));
    if (!notSaved) { p.enDisco = p.texto; p.nota = ""; }
    s.marcarSucias();
    s.pintarPestanas();
    await s.refrescarErrores(r.errores);
    notify(notSaved ? r.errores.join("; ") : (r.errores || []).length ? t("fe_edit.saved_partial", { rel: p.rel }) : t("fe_edit.saved", { rel: p.rel }),
      notSaved || (r.errores || []).length ? "mal" : "");
    await s.alGuardado(p.rel);
  }
  s.guardar = guardar;

async function guardarTodo() {
    for (const p of s.pestanas.filter(s.sucia)) await s.guardar(p);
  }
  s.guardarTodo = guardarTodo;
}
