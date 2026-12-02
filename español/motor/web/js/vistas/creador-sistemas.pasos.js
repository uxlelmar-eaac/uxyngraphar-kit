import { catalogo, obtener, enviar } from "../api.js";
import { h, vaciar, boton, insignia, icono, avisar, avisarConAccion, dialogo, menu } from "../ui.js";
import { eliminarSistemas } from "./mis-sistemas.js";
import { visorBorradorWeb } from "./editor-archivos.js";
import { anotar } from "../registro.js";
import {
  editorSistema, crearSistema,
  descargarZipSistema, instalarEnProyecto, publicarEnMercado,
} from "./creador-editor.js";
import { chatAgente, sincronizarBorrador, panelSugerencias, filtrarPropuestasPendientes } from "./creador.js";
import { inicioConAgente } from "./creador-inicio.js";
import { describirMarcador, leerOrigen, guardarOrigen, moverOrigen, desdePendientes } from "./creador-estado.js";

export const CLAVE = "uxyn-taller-zonas-v2";

export const CLAVE_ARCHIVADOS = "uxyn-taller-mostrar-archivados";

export const ZONAS = [
  ["sistema", "Sistema"],
  ["agente", "uxyn"],
];

export function leerZonas() {
  const defecto = { sistema: true, agente: true };
  try {
    const guardado = JSON.parse(localStorage.getItem(CLAVE) || "{}");
    return { ...defecto, ...guardado, sistema: true };
  } catch {
    return defecto;
  }
}

export function guardarZonas(zonas) {
  try { localStorage.setItem(CLAVE, JSON.stringify(zonas)); } catch { /* sin almacenamiento */ }
}

export const ARCHIVOS_PROPOSITO = ["sistema.uxyn.json", "readme.uxyn.md"];

export const ARCHIVOS_REGLAS = ["sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md"];

export const REGLA_PERMISOS = "En sistema.uxyn.json, permisos.acciones.agente y solo_persona son listas de «scripts/….py [subcomando]» (o []); sin texto libre.";

export const ROL_ARCHIVO = {
  "sistema.uxyn.json": "El manifiesto: título, qué resuelve, alcance, permisos y palabras que lo activan.",
  "readme.uxyn.md": "La presentación para quien lo instala: qué hace y cómo se usa.",
  "sistema.uxyn.md": "Qué garantiza, cuándo se usa, qué necesita y qué deja.",
  "limites.uxyn.md": "Las reglas duras, comprobables, y cuándo el agente debe parar y preguntar.",
  "permisos.uxyn.md": "Qué hace el agente solo y qué queda siempre para la persona.",
  "memorias.uxyn.md": "Qué debe recordar entre conversaciones y qué no hace falta guardar.",
};

export const PASOS = [
  {
    id: "proposito", titulo: "Propósito", lema: "Qué resuelve y qué deja fuera",
    guia: "Todo sistema de gobernanza empieza por su razón de ser: el problema concreto que resuelve, lo que queda fuera "
      + "y cuándo debe activarse. Rellénalo en el formulario; el resto del sistema se apoya en esto.",
    pedido: "Completa el propósito del sistema: en sistema.uxyn.json, título, descripción, alcance.problemas, fuera_de_alcance y "
      + "activación; y el readme.uxyn.md. Sustituye los marcadores {{…}} de esos archivos y déjalo en «Por revisar».",
  },
  {
    id: "reglas", titulo: "Reglas", lema: "Límites, permisos y memoria",
    guia: "El corazón del sistema: lo que el agente nunca hace, lo que solo decide la persona y lo que hay que recordar. "
      + "Escribe reglas concretas y comprobables («no aprueba un PR sin pruebas»), no buenas intenciones.",
    pedido: "Completa las reglas del sistema (sistema.uxyn.md, limites.uxyn.md, permisos.uxyn.md y memorias.uxyn.md): reglas duras y "
      + `comprobables, cuándo parar y preguntar, y qué queda solo para la persona. Sustituye los marcadores {{…}}. ${REGLA_PERMISOS} `
      + "Déjalo en «Por revisar».",
  },
  {
    id: "piezas", titulo: "Flujo y piezas", lema: "Proceso, prompts, skills y plantillas",
    guia: "Cómo trabaja el agente con estas reglas: las fases del proceso, los prompts, las skills y las plantillas. "
      + "Activa solo las piezas que necesitas y rellena sus huecos.",
    pedido: "Completa el flujo y las piezas del sistema (proceso/, prompts/, skills/, plantillas, referencia, ejemplos y "
      + "pruebas) de forma coherente con sistema.uxyn.md y limites.uxyn.md. Sustituye los marcadores {{…}} y déjalo en «Por revisar».",
  },
  {
    id: "probar", titulo: "Probar", lema: "Valida y ponlo a prueba",
    guia: "Antes de usarlo de verdad: el validador comprueba que no falte nada y el simulador actúa como el agente que "
      + "seguirá el sistema. Pídele algo que debería rechazar y mira si lo rechaza.",
    pedido: "Revisa el sistema completo y dime, en lenguaje sencillo, qué le falta o qué mejorarías.",
  },
  {
    id: "entregar", titulo: "Entregar", lema: "Instálalo, guárdalo o publícalo",
    guia: "Lleva el sistema a donde trabajan tus agentes: instálalo en un proyecto, guárdalo en la web, descárgalo o "
      + "publícalo en el Mercado. Cada vez que lo mejores, sube su versión.",
    pedido: null,
  },
];

export const PASO = Object.fromEntries(PASOS.map((p) => [p.id, p]));

export function pasoDeArchivo(rel) {
  if (ARCHIVOS_PROPOSITO.includes(rel)) return "proposito";
  if (ARCHIVOS_REGLAS.includes(rel)) return "reglas";
  return "piezas";
}

export function archivoDeError(texto) {
  const t = String(texto).replace(/^nomenclatura:\s*/, "");
  const ruta = (t.match(/^([\w./<>-]+\.(?:json|md|py)):/) || [])[1];
  if (ruta) return ruta;
  if (/^(activaci[oó]n|t[ií]tulo|id\b|alcance|familia|permisos|descripci[oó]n|versi[oó]n|editor)/i.test(t)) return "sistema.uxyn.json";
  return null;
}

export function resolverPasos({ pendientes = null, propuestas = 0, enProyecto = [], publicado = false } = {}) {
  const p = desdePendientes(pendientes);
  const porPaso = Object.fromEntries(PASOS.map((x) => [x.id, { hecho: false, huecos: 0, problemas: [], archivos: new Map() }]));
  for (const m of p.marcadores) {
    const rel = m.archivo || m.file || "";
    const paso = porPaso[pasoDeArchivo(rel)];
    paso.huecos += 1;
    const previo = paso.archivos.get(rel);
    if (previo) previo.huecos += 1;
    else paso.archivos.set(rel, { huecos: 1, linea: m.linea || m.line || null, texto: describirMarcador(m) });
  }
  for (const e of p.errores) {
    const texto = String(e);
    if (/marcadores sin rellenar/.test(texto)) continue;   // ya contados como huecos
    const rel = archivoDeError(texto);
    const destino = rel ? porPaso[pasoDeArchivo(rel)] : porPaso.probar;
    destino.problemas.push({ rel: rel || null, texto });
    if (rel && !destino.archivos.has(rel)) destino.archivos.set(rel, { huecos: 0, linea: null, texto });
  }
  for (const id of ["proposito", "reglas", "piezas"]) {
    porPaso[id].hecho = pendientes != null && !porPaso[id].huecos && !porPaso[id].problemas.length;
  }
  porPaso.probar.hecho = pendientes != null && p.listo === true && !p.errores.length && !propuestas;
  porPaso.entregar.hecho = (enProyecto || []).length > 0 || !!publicado;
  const recomendado = ["proposito", "reglas", "piezas", "probar"].find((id) => !porPaso[id].hecho) || "entregar";
  return { pasos: porPaso, recomendado, siguiente: p.siguiente };
}

export function textoEstadoPaso(id, e) {
  if (e.hecho) return id === "entregar" ? "Entregado" : "Listo";
  if (id === "probar") return e.problemas.length ? `${e.problemas.length} por corregir` : "Por validar";
  if (id === "entregar") return "Cuando quieras";
  const n = e.huecos + e.problemas.length;
  return n === 1 ? "1 hueco" : `${n} huecos`;
}

export function insigniasDonde({ enEquipo, enProyecto, publicado, enWeb }) {
  const nodos = [];
  if (enEquipo) nodos.push(insignia("en este equipo", "bien"));
  if (enWeb) nodos.push(insignia("en la web", "acento"));
  if ((enProyecto || []).length) nodos.push(insignia(`instalado en ${enProyecto.length === 1 ? enProyecto[0] : `${enProyecto.length} proyectos`}`, "bien"));
  if (publicado) nodos.push(insignia("en el Mercado", "acento"));
  return nodos.length ? h("span", { class: "fila insignias-donde" }, nodos) : null;
}
