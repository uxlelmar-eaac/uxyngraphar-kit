/** editor-archivos.arbol */
import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";

import * as _pre from "./editor-archivos.pasos.js";
import { PREFERIDOS, RE_ARCHIVO_LINEA, arbolDeRutas, tamanoLegible, vistaBinaria, erroresPorArchivo } from "./editor-archivos.pasos.js";
import { CAPAS, QUE_ES, capaDe } from "./estructura-sistema.js";

export function instalar_arbol(s) {
  const _p = _pre;

const sucia = (p) => p.tipo === "archivo" && p.enDisco !== null && p.texto !== p.enDisco;
  s.sucia = sucia;

const haySinGuardar = () => s.pestanas.some(s.sucia);
  s.haySinGuardar = haySinGuardar;

async function cargarLista() {
    s.rutas = await obtener("/api/catalogo/archivos", { id: s.id });
    for (const v of [...s.virtuales]) if (s.rutas.some((r) => r.startsWith(`${v}/`))) s.virtuales.delete(v);
  }
  s.cargarLista = cargarLista;

function guardarPlegadas() { try { localStorage.setItem(s.claveArbol, JSON.stringify([...s.plegadas])); } catch { /* */ } }
  s.guardarPlegadas = guardarPlegadas;

function fila({ rel, nombre, carpeta, nivel }) {
    const errs = carpeta ? [...s.errores.mapa.keys()].filter((r) => r.startsWith(`${rel}/`)).length : (s.errores.mapa.get(rel) || []).length;
    const abierta = !carpeta && s.pestanas.some((p) => p.tipo === "archivo" && p.rel === rel);
    const capa = capaDe(rel);
    const tip = `${CAPAS[capa]?.nombre || ""} · ${QUE_ES[rel] || rel}`;
    const el = h("li", { role: "treeitem", class: `ide-nodo ${carpeta ? "es-carpeta" : "es-archivo"} capa-${capa}${s.activa?.rel === rel && s.activa?.tipo === "archivo" ? " activo" : ""}`,
      "data-rel": rel, "aria-expanded": carpeta ? String(!s.plegadas.has(rel)) : null },
    h("div", { class: "ide-nodo-fila", style: `--nivel:${nivel}` },
      h("button", { type: "button", class: "ide-nodo-nombre", title: tip,
        onclick: () => {
          if (carpeta) { if (s.plegadas.has(rel)) s.plegadas.delete(rel); else s.plegadas.add(rel); s.guardarPlegadas(); s.pintarArbol(); }
          else s.abrirArchivo(rel).catch((e) => avisar(e.message || String(e), "mal"));
        } },
      carpeta ? h("span", { class: "ide-flecha", texto: s.plegadas.has(rel) ? "▸" : "▾" }) : h("span", { class: "ide-flecha" }),
      h("span", { class: "ide-capa-punto", "aria-hidden": "true" }),
      icono(carpeta ? "carpeta" : "lista"), h("span", { class: "ide-nodo-texto", texto: nombre }),
      abierta && s.pestanas.some((p) => p.rel === rel && s.sucia(p)) ? h("span", { class: "punto-sucio", title: "Sin guardar", texto: "●" }) : null,
      errs ? h("span", { class: "ide-err", title: `${errs} aviso(s) de validación`, texto: String(errs) }) : null),
    h("button", { type: "button", class: "boton fantasma pequeno solo-icono ide-nodo-menu", "aria-haspopup": "menu", title: `Opciones de ${nombre}`, "aria-label": `Opciones de ${nombre}`,
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, carpeta ? s.opcionesCarpeta(rel) : s.opcionesArchivo(rel)); } }, icono("puntos"))));
    return el;
  }
  s.fila = fila;

function pintarArbol() {
    const items = [];
    const recorrer = (nodo, prefijo, nivel) => {
      for (const nombre of [...nodo.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefijo ? `${prefijo}/${nombre}` : nombre;
        items.push(s.fila({ rel, nombre, carpeta: true, nivel }));
        if (!s.plegadas.has(rel)) recorrer(nodo.carpetas.get(nombre), rel, nivel + 1);
      }
      const orden = (r) => { const i = PREFERIDOS.indexOf(r); return i < 0 ? 99 : i; };
      for (const rel of [...nodo.archivos].sort((a, b) => orden(a) - orden(b) || a.localeCompare(b))) {
        items.push(s.fila({ rel, nombre: rel.split("/").pop(), carpeta: false, nivel }));
      }
    };
    recorrer(arbolDeRutas(s.rutas, [...s.virtuales]), "", 0);
    vaciar(s.arbol, items.length ? items : h("li", { class: "tenue", texto: "Sin archivos." }));
  }
  s.pintarArbol = pintarArbol;

const opcionesArchivo = (rel) => [
    { texto: "Abrir", icono: "editar", accion: () => s.abrirArchivo(rel) },
    { texto: "Renombrar o mover…", icono: "editar", accion: () => s.renombrar(rel, false).catch((e) => avisar(e.message, "mal")) },
    { texto: "Copiar la ruta", icono: "copiar", accion: () => navigator.clipboard?.writeText(rel).then(() => avisar("Ruta copiada")) },
    "-",
    { texto: "Borrar…", icono: "basura", peligro: true, accion: () => s.borrar(rel, false).catch((e) => avisar(e.message, "mal")) },
  ];
  s.opcionesArchivo = opcionesArchivo;

const opcionesCarpeta = (rel) => [
    { texto: "Archivo nuevo aquí…", icono: "mas", accion: () => s.nuevoArchivo(rel).catch((e) => avisar(e.message, "mal")) },
    { texto: "Carpeta nueva aquí…", icono: "carpeta", accion: () => s.nuevaCarpeta(rel).catch((e) => avisar(e.message, "mal")) },
    { texto: "Renombrar o mover…", icono: "editar", accion: () => s.renombrar(rel, true).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Borrar la carpeta…", icono: "basura", peligro: true, accion: () => s.borrar(rel, true).catch((e) => avisar(e.message, "mal")) },
  ];
  s.opcionesCarpeta = opcionesCarpeta;

const limpiar = (r) => String(r || "").trim().replace(/^\/+|\/+$/g, "");
  s.limpiar = limpiar;

async function nuevoArchivo(carpeta = "") {
    const r = await pedirDatos({ titulo: "Archivo nuevo", explicacion: "Sin espacios ni tildes; puedes usar carpetas: ejemplos/caso.md",
      campos: [{ nombre: "rel", etiqueta: "Ruta", valor: carpeta ? `${carpeta}/` : "" }], si: "Crear" });
    const rel = s.limpiar(r?.rel);
    if (!rel || rel.endsWith("/")) return;
    if (s.rutas.includes(rel)) return s.abrirArchivo(rel);
    const inicial = rel.endsWith(".md") ? `# ${rel.split("/").pop().replace(/\.md$/, "")}\n` : rel.endsWith(".json") ? "{}\n" : "";
    await enviar("/api/catalogo/archivo", { id: s.id, rel, contenido: s.inicial });
    await s.cargarLista();
    await s.abrirArchivo(rel);
    await s.refrescarErrores();
    await alCambiarArchivos();
  }
  s.nuevoArchivo = nuevoArchivo;

async function nuevaCarpeta(padre = "") {
    const r = await pedirDatos({ titulo: "Carpeta nueva", explicacion: "Aparece en el árbol al momento; se guarda en el disco cuando crees un archivo dentro.",
      campos: [{ nombre: "nombre", etiqueta: "Nombre", valor: padre ? `${padre}/` : "" }], si: "Crear" });
    const rel = s.limpiar(r?.nombre);
    if (!rel) return;
    if (!/^[\w./-]+$/.test(rel)) throw new Error("Nombre de carpeta: letras sin tildes, números, guiones y barras.");
    s.virtuales.add(rel);
    s.plegadas.delete(rel);
    s.pintarArbol();
  }
  s.nuevaCarpeta = nuevaCarpeta;

async function renombrar(rel, carpeta) {
    if (carpeta && s.virtuales.has(rel) && !s.rutas.some((r) => r.startsWith(`${rel}/`))) {
      const r = await pedirDatos({ titulo: "Renombrar carpeta", campos: [{ nombre: "a", etiqueta: "Nombre nuevo", valor: rel }], si: "Renombrar" });
      const a = s.limpiar(r?.a);
      if (a && a !== rel) { s.virtuales.delete(rel); s.virtuales.add(a); s.pintarArbol(); }
      return;
    }
    const afectadas = s.pestanas.filter((p) => p.tipo === "archivo" && (p.rel === rel || p.rel.startsWith(`${rel}/`)));
    if (afectadas.some(s.sucia)) throw new Error("Guarda o descarta antes los cambios de los archivos que vas a mover.");
    const r = await pedirDatos({ titulo: carpeta ? "Renombrar o mover la carpeta" : "Renombrar o mover el archivo",
      explicacion: "Escribe la ruta nueva dentro del sistema.", campos: [{ nombre: "a", etiqueta: "Ruta nueva", valor: rel }], si: "Renombrar" });
    const a = s.limpiar(r?.a);
    if (!a || a === rel) return;
    const hecho = await enviar("/api/catalogo/archivo/renombrar", { id: s.id, de: rel, a });
    for (const p of afectadas) { p.rel = a + p.rel.slice(rel.length); p.clave = `archivo:${p.rel}`; p.lenguaje = lenguajeDe(p.rel); }
    await s.cargarLista();
    s.mostrarActiva();
    s.pintarPestanas();
    await s.refrescarErrores(hecho.errores);
    avisar(`${rel} → ${a}`);
    await alCambiarArchivos();
  }
  s.renombrar = renombrar;

async function borrar(rel, carpeta) {
    if (carpeta && s.virtuales.has(rel) && !s.rutas.some((r) => r.startsWith(`${rel}/`))) { s.virtuales.delete(rel); s.pintarArbol(); return; }
    const dentro = carpeta ? s.rutas.filter((r) => r.startsWith(`${rel}/`)) : [rel];
    const ok = await confirmar({ titulo: carpeta ? `¿Borrar la carpeta ${rel}?` : `¿Borrar ${rel}?`, peligro: true, si: "Borrar",
      texto: carpeta ? `Se borran ${dentro.length} archivo(s): ${dentro.slice(0, 6).join(", ")}${dentro.length > 6 ? "…" : ""}.` : "Se borra del sistema en este equipo." });
    if (!ok) return;
    const hecho = await enviar("/api/catalogo/archivo/borrar", { id: s.id, rel, ...(carpeta ? { carpeta: true } : {}) });
    for (const p of [...s.pestanas]) if (p.tipo === "archivo" && dentro.includes(p.rel)) s.quitarPestana(p);
    await s.cargarLista();
    s.pintarPestanas();
    await s.refrescarErrores(hecho.errores);
    s.mostrarActiva();
    avisar(carpeta ? `Carpeta ${rel} borrada` : `${rel} borrado`);
    await alCambiarArchivos();
  }
  s.borrar = borrar;

function guardarEstadoActiva() {
    if (s.activa?.tipo === "archivo") { s.activa.texto = s.editor.valor(); s.activa.vista = s.editor.estado(); }
  }
  s.guardarEstadoActiva = guardarEstadoActiva;

async function abrirArchivo(rel, { linea = null } = {}) {
    let p = s.pestanas.find((x) => (x.tipo === "archivo" || x.tipo === "binario") && x.rel === rel);
    if (!p) {
      const r = await obtener("/api/catalogo/archivo", { id: s.id, rel });
      if (r.binario) {
        p = { clave: `binario:${rel}`, tipo: "binario", rel, info: r };
      } else {
        p = { clave: `archivo:${rel}`, tipo: "archivo", rel, texto: r.contenido, enDisco: r.contenido, lenguaje: lenguajeDe(rel), vista: null, nota: "" };
      }
      s.pestanas.push(p);
    }
    s.activar(p);
    if (linea) s.editor.irALinea(linea);
    return p;
  }
  s.abrirArchivo = abrirArchivo;
}
