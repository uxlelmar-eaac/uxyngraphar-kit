/** editor-archivos.edicion */
import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";

import * as _pre from "./editor-archivos.pasos.js";
import { PREFERIDOS, RE_ARCHIVO_LINEA, arbolDeRutas, tamanoLegible, vistaBinaria, erroresPorArchivo } from "./editor-archivos.pasos.js";

export function instalar_edicion(s) {
  const _p = _pre;

function abrirDiferencias(rel, antes, despues, titulo = "Sugerencia") {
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
    if (p?.tipo === "binario") vaciar(s.zonaBinaria, vistaBinaria(p.rel, p.info));
    s.selPrevia.hidden = !(p?.tipo === "archivo" && p.lenguaje === "md");
    if (p?.tipo === "archivo") {
      s.editor.fijar(p.texto, p.lenguaje);
      s.editor.restaurar(p.vista);
      const marcas = {};
      for (const e of s.errores.mapa.get(p.rel) || []) if (e.linea) marcas[e.linea] = (marcas[e.linea] ? `${marcas[e.linea]}\n` : "") + e.texto;
      s.editor.marcar(marcas);
    }
    if (p?.tipo === "diff") s.pintarDiff(p);
    s.aplicarPrevia();
    s.pintarEstado();
  }
  s.mostrarActiva = mostrarActiva;

function pintarDiff(p) {
    vaciar(s.zonaDiff,
      h("div", { class: "fila separada ide-diff-cabeza" },
        h("div", {}, h("b", { texto: `${p.titulo} · ${p.rel}` }), h("div", { class: "tenue", texto: "Izquierda: antes · derecha: lo que propone uxyn. Decide en «Por revisar»." })),
        h("div", { class: "fila" },
          p.despues !== null && p.despues !== undefined ? boton("Llevar la propuesta al editor", async () => {
            const f = s.rutas.includes(p.rel) ? await s.abrirArchivo(p.rel) : null;
            if (!f) {
              await enviar("/api/catalogo/archivo", { id: s.id, rel: p.rel, contenido: "" });
              await s.cargarLista();
              await s.abrirArchivo(p.rel);
            }
            const objetivo = s.pestanas.find((x) => x.tipo === "archivo" && x.rel === p.rel);
            objetivo.texto = p.despues;
            if (objetivo.enDisco === "" && !f) objetivo.enDisco = "";
            s.mostrarActiva();
            s.marcarSucias();
            avisar("La propuesta está en el editor sin guardar: revísala y pulsa Ctrl+S para guardarla.");
          }, { clase: "pequeno", icono: "editar" }) : null,
          s.rutas.includes(p.rel) ? boton("Abrir el archivo", () => s.abrirArchivo(p.rel), { clase: "pequeno" }) : null)),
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
    if (s.sucia(p) && !(await confirmar({ titulo: "Cambios sin guardar", texto: `${p.rel} tiene cambios sin guardar. Si cierras la pestaña, se pierden.`, si: "Cerrar sin guardar", peligro: true }))) return;
    s.quitarPestana(p);
    s.mostrarActiva();
    s.pintarPestanas();
    s.pintarArbol();
  }
  s.cerrar = cerrar;

function pintarPestanas() {
    vaciar(s.barraPestanas, s.pestanas.map((p) => {
      const t = h("div", { class: `ide-pestana${p === s.activa ? " activa" : ""}${s.sucia(p) ? " sucia" : ""}${p.tipo === "diff" ? " es-diff" : ""}`, "data-clave": p.clave },
        h("button", { type: "button", role: "tab", "aria-selected": String(p === s.activa), class: "ide-pestana-nombre", title: p.tipo === "diff" ? `${p.titulo}: ${p.rel}` : p.rel,
          onclick: () => s.activar(p) },
        p.tipo === "diff" ? "± " : "", p.rel.split("/").pop(), h("span", { class: "punto-sucio", "aria-label": "sin guardar", texto: s.sucia(p) ? " ●" : "" })),
        h("button", { type: "button", class: "ide-pestana-cerrar", "aria-label": `Cerrar ${p.rel}`, title: "Cerrar", texto: "×",
          onclick: () => s.cerrar(p).catch((e) => avisar(e.message, "mal")) }));
      t.addEventListener("auxclick", (e) => { if (e.button === 1) s.cerrar(p); });
      return t;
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
      const punto = el.querySelector(".punto-sucio");
      if (punto) punto.textContent = s.sucia(p) ? " ●" : "";
    }
    s.botonGuardarTodo.hidden = s.pestanas.filter(s.sucia).length < 2;
    const nodo = s.activa?.tipo === "archivo" ? s.arbol.querySelector(`[data-rel="${CSS.escape(s.activa.rel)}"] .ide-nodo-nombre`) : null;
    if (nodo) {
      const punto = nodo.querySelector(".punto-sucio");
      if (s.sucia(s.activa) && !punto) nodo.append(h("span", { class: "punto-sucio", title: "Sin guardar", texto: "●" }));
      if (!s.sucia(s.activa) && punto) punto.remove();
    }
    s.pintarEstado();
  }
  s.marcarSucias = marcarSucias;

function pintarEstado() {
    if (s.activa?.tipo === "binario") { vaciar(s.estado, h("span", { texto: s.activa.rel }), h("span", { texto: `${s.activa.info.tipo} · ${tamanoLegible(s.activa.info.tamano)} · solo lectura` })); return; }
    if (s.activa?.tipo !== "archivo") { vaciar(s.estado, s.activa ? h("span", { texto: `Diferencias · ${s.activa.rel}` }) : null); return; }
    const pos = s.editor.posicion();
    vaciar(s.estado,
      h("span", { texto: s.activa.rel }),
      h("span", { texto: `Línea ${pos.linea}, columna ${pos.columna} · ${pos.lineas} líneas` }),
      h("span", { texto: NOMBRE_LENGUAJE[s.activa.lenguaje] || "Texto" }),
      s.sucia(s.activa) ? h("span", { class: "insignia nota", texto: "sin guardar" }) : h("span", { class: "tenue", texto: "guardado" }),
      s.activa.nota ? h("span", { class: "aviso-linea", texto: s.activa.nota }) : null);
  }
  s.pintarEstado = pintarEstado;

function programarPrevia() { clearTimeout(s.temporizadorPrevia); temporizadorPrevia = setTimeout(s.pintarPrevia, 180); }
  s.programarPrevia = programarPrevia;

function pintarPrevia() { if (!s.previa.hidden && s.activa?.tipo === "archivo") vaciar(s.previa, markdownANodos(s.editor.valor())); }
  s.pintarPrevia = pintarPrevia;

function aplicarPrevia() {
    const md = s.activa?.tipo === "archivo" && s.activa.lenguaje === "md";
    const modo = md ? s.modoPrevia : "editor";
    s.trabajo.dataset.previa = modo;
    s.previa.hidden = modo === "editor";
    s.divPrevia.hidden = modo !== "dividido";
    if (modo === "previa") s.editor.nodo.hidden = true;
    s.pintarPrevia();
  }
  s.aplicarPrevia = aplicarPrevia;

async function refrescarErrores(validacion) {
    let p = null;
    try { p = await obtener("/api/catalogo/pendientes", { id: s.id }); } catch { p = { errores: validacion || [], marcadores: [] }; }
    s.errores = erroresPorArchivo(p, s.rutas);
    const total = [...s.errores.mapa.values()].reduce((s, l) => s + l.length, 0) + s.errores.generales.length;
    vaciar(s.problemas,
      h("summary", {}, total ? `Problemas (${total})` : "Sin problemas de validación"),
      h("ul", { class: "lista ide-problemas-lista" },
        [...s.errores.mapa.entries()].flatMap(([rel, lista]) => lista.map((e) => h("li", {},
          h("button", { type: "button", class: "enlace", texto: `${rel}${e.linea ? `:${e.linea}` : ""}`,
            onclick: () => s.abrirArchivo(rel, { linea: e.linea }).catch((x) => avisar(x.message, "mal")) }), " ", e.texto))),
        s.errores.generales.map((e) => h("li", { texto: e }))));
    s.problemas.hidden = false;
    if (s.activa?.tipo === "archivo") {
      const marcas = {};
      for (const e of s.errores.mapa.get(s.activa.rel) || []) if (e.linea) marcas[e.linea] = (marcas[e.linea] ? `${marcas[e.linea]}\n` : "") + e.texto;
      s.editor.marcar(marcas);
    }
    s.pintarArbol();
  }
  s.refrescarErrores = refrescarErrores;

async function guardar(p = s.activa) {
    if (!p || p.tipo !== "archivo") return avisar("Abre un archivo para guardarlo.", "mal");
    if (p === s.activa) p.texto = s.editor.valor();
    const r = await enviar("/api/catalogo/archivo", { id: s.id, rel: p.rel, contenido: p.texto });
    const noGuardado = (r.errores || []).some((e) => String(e).startsWith("no guardado"));
    if (!noGuardado) { p.enDisco = p.texto; p.nota = ""; }
    s.marcarSucias();
    s.pintarPestanas();
    await s.refrescarErrores(r.errores);
    avisar(noGuardado ? r.errores.join("; ") : (r.errores || []).length ? `${p.rel} guardado; al sistema aún le falta algo (mira «Problemas»)` : `${p.rel} guardado`,
      noGuardado || (r.errores || []).length ? "mal" : "");
    await alGuardado(p.rel);
  }
  s.guardar = guardar;

async function guardarTodo() {
    for (const p of s.pestanas.filter(s.sucia)) await s.guardar(p);
  }
  s.guardarTodo = guardarTodo;
}
