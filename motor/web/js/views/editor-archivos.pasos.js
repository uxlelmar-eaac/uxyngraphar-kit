import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";

export const PREFERIDOS = ["sistema.uxyn.md", "readme.uxyn.md", "sistema.uxyn.json"];

export const RE_ARCHIVO_LINEA = /([\w./-]+\.(?:md|json|py|ya?ml|sh|txt))(?::(\d+))?/;

export function arbolDeRutas(rutas, extras = []) {
  const raiz = { carpetas: new Map(), archivos: [] };
  const carpetaDe = (partes) => {
    let nodo = raiz;
    for (const p of partes) {
      if (!nodo.carpetas.has(p)) nodo.carpetas.set(p, { carpetas: new Map(), archivos: [] });
      nodo = nodo.carpetas.get(p);
    }
    return nodo;
  };
  for (const c of extras) carpetaDe(c.split("/").filter(Boolean));
  for (const r of rutas) {
    const partes = r.split("/");
    carpetaDe(partes.slice(0, -1)).archivos.push(r);
  }
  return raiz;
}

export function tamanoLegible(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1).replace(".", ",")} KB`;
  return `${(n / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

export function vistaBinaria(rel, info) {
  const nombre = rel.split("/").pop();
  return h("div", { class: "ide-binario-cuerpo" },
    info.datos
      ? h("img", { class: "ide-binario-imagen", src: `data:${info.tipo};base64,${info.datos}`, alt: `Vista previa de ${nombre}` })
      : h("div", { class: "ide-binario-icono" }, icono("lista")),
    h("p", {}, h("b", { texto: nombre })),
    h("p", { class: "tenue", texto: `${info.tipo} · ${tamanoLegible(info.tamano)}. Archivo binario: se ve aquí en solo lectura, se conserva en el sistema y viaja en el .zip; el borrador web solo guarda texto.` }));
}

export function erroresPorArchivo(pendientes, rutas) {
  const mapa = new Map();
  const generales = [];
  const poner = (rel, linea, texto) => { if (!mapa.has(rel)) mapa.set(rel, []); mapa.get(rel).push({ linea, texto }); };
  for (const m of pendientes?.marcadores || []) poner(m.archivo, m.linea, `Hueco por rellenar ${m.marcador}`);
  for (const e of pendientes?.errores || []) {
    if (/marcadores sin rellenar/.test(e)) continue;   // ya están por línea
    const m = RE_ARCHIVO_LINEA.exec(e);
    const rel = m && rutas.find((r) => r === m[1] || r.endsWith(`/${m[1]}`));
    if (rel) poner(rel, m[2] ? Number(m[2]) : null, e);
    else generales.push(e);
  }
  return { mapa, generales };
}
