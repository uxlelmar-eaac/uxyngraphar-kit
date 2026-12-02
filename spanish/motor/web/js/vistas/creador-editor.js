// Editor del Taller: archivos + formulario + piezas. Las salidas (zip, sync, instalar, publicar)
// viven en la barra de salida del taller; aquí quedan los retoques de versión.

import { obtener, enviar, catalogo, nombreDe } from "../api.js";
import { h, vaciar, boton, avisar, dialogo, pestanas, confirmar, pedirDatos, insignia, elegirVarios, icono } from "../ui.js";
import { inicioConAgente } from "./creador-inicio.js";
import { construirZip, descargarBlob } from "./sistema-zip.js";
import { explorador } from "./editor-archivos.js";
import { modoImportar } from "./importar-sistema.js";
import { crearSistema, formularioBasico } from './creador-editor.crear.js';

export const PIEZAS = {
  proceso: "Proceso por fases", skills: "Habilidades del agente", componentes: "Componentes", herramientas: "Herramientas",
  andamiaje: "Estructura de carpetas", plantillas: "Plantillas", referencia: "Referencia", ejemplos: "Ejemplos",
  pruebas: "Pruebas", cambios: "Historial de cambios",
};
export const FAMILIAS = { proceso: "Proceso", codigo: "Código", arquitectura: "Arquitectura", documentacion: "Documentación",
  seguridad: "Seguridad", producto: "Producto", plataforma: "Plataforma" };

function bytesLegibles(n) {
  if (n < 1024) return `${n} bytes`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KiB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MiB`;
}

/** Descarga el sistema local como .zip (archivos de texto del catálogo). */
export async function descargarZipSistema(id) {
  const lista = await obtener("/api/catalogo/archivos", { id });
  const files = [];
  for (const rel of lista) {
    const { contenido } = await obtener("/api/catalogo/archivo", { id, rel });
    files.push({ path: `${id}/${rel}`, data: new TextEncoder().encode(contenido) });
  }
  if (!files.length) throw new Error("Este sistema no tiene archivos para empaquetar.");
  descargarBlob(construirZip(files), `${id}.zip`);
  avisar(`Descargado ${id}.zip`);
}

/** Diálogo: elige proyectos registrados e instala el sistema (`/api/catalogo/instalar-en`). */
export async function instalarEnProyecto(id, titulo) {
  const lista = (await obtener("/api/proyectos")).filter((p) => p.existe);
  if (!lista.length) {
    avisar("Primero añade algún proyecto en «Proyectos».", "mal");
    return null;
  }
  const opciones = lista.map((p) => ({
    valor: p.ruta,
    titulo: p.nombre,
    detalle: (p.sistemas || []).includes(id) ? "ya lo tiene" : (p.grupo || ""),
  }));
  const eleccion = elegirVarios(opciones);
  const repos = await dialogo({
    titulo: `Instalar «${titulo || id}»`,
    contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "Marca los proyectos donde quieres instalarlo." }),
      eleccion.nodo),
    acciones: [{
      texto: "Instalar",
      clase: "primario",
      accion: () => eleccion.valores().length ? eleccion.valores() : (avisar("Marca al menos un proyecto", "mal"), false),
    }],
  });
  if (!repos) return null;
  const resultados = await enviar("/api/catalogo/instalar-en", { ids: [id], repos });
  const zona = h("ul", { class: "lista" });
  vaciar(zona, resultados.map((r) => h("li", {},
    h("b", { class: "espacio", texto: nombreDe(r.ruta) }),
    r.error ? h("span", { class: "insignia mal", texto: r.error })
      : insignia(r.instalados.length ? "instalado" : "ya lo tenía", "bien"))));
  await dialogo({ titulo: "Resultado", contenido: zona, cancelar: "Cerrar", acciones: [] });
  return resultados;
}

/** Proyectos donde está instalado este id. */
export async function proyectosConSistema(id) {
  const lista = await obtener("/api/proyectos").catch(() => []);
  return lista.filter((p) => p.existe && (p.sistemas || []).includes(id)).map((p) => p.nombre || nombreDe(p.ruta));
}

/** Publica el sistema en el Mercado (versión inmutable). Distinto de «Guardar borrador en la web». */
export async function publicarEnMercado(id, zona, { alPublicar = null } = {}) {
  const cuenta = await obtener("/api/cuenta");
  const usuario = (cuenta.usuario || "").replace(/^@/, "");
  if (!usuario || cuenta.tipo === "ninguna") {
    avisar("Inicia sesión en «Cuenta» antes de publicar en el Mercado.", "mal");
    return;
  }
  const previa = await enviar("/api/catalogo/publicar", { id, simular: true });
  const editor = (previa.editor || "").replace(/^@/, "");
  const distinto = editor !== usuario;
  const marca = distinto ? h("input", { type: "checkbox" }) : null;
  const destino = zona || document.createElement("div");

  async function confirmarYSubir() {
    if (distinto && !marca?.checked) {
      avisar(`Marca «Usar @${usuario} como editor» antes de publicar.`, "mal");
      return;
    }
    const r = await enviar("/api/catalogo/publicar", { id, simular: false, alinear_editor: !!marca?.checked });
    vaciar(destino);
    avisar(`Publicado ${r.editor}/${r.id}@${r.version}`);
    if (alPublicar) await alPublicar(r);
  }

  vaciar(destino,
    h("div", { class: "banda" },
      h("b", { texto: "Publicar en el Mercado" }),
      h("p", { texto: `${previa.editor || editor}/${previa.id}@${previa.version}` }),
      h("p", { class: "tenue", texto: `${bytesLegibles(previa.tamano || 0)} · sha256 ${previa.sha256 || "?"}` }),
      h("p", { texto: distinto
        ? `El sistema declara editor «${editor}» y tu sesión es @${usuario}. Marca la casilla para alinearlo antes de publicar.`
        : `Se publicará con tu cuenta @${usuario}. Esta versión queda fija: para cambiarla luego publicarás una versión nueva.` }),
      distinto ? h("label", { class: "casilla" }, marca, h("span", { texto: `Usar @${usuario} como editor` })) : null,
      h("div", { class: "fila" },
        boton("Cancelar", () => vaciar(destino), { clase: "pequeno fantasma" }),
        boton("Publicar", confirmarYSubir, { clase: "pequeno primario" }))));
}

const leerJSON = (texto) => { try { return JSON.parse(texto); } catch { return null; } };

/** Formulario de lo básico de sistema.uxyn.json: título, qué resuelve, tipo, problemas y lo que queda fuera. */

/**
 * Editor de un sistema del catálogo local. Archivos visibles por defecto.
 * Devuelve { nodo, rutaActual, textarea, recargar, abrirPestana, panelPublicar }.
 */
export async function editorSistema(id, { alCambiar = async () => {}, pestanaInicial = "archivos", alPedirSeccion = null } = {}) {
  const piezas = h("div", { class: "piezas" });
  const basico = h("div", { class: "pila" });
  const sincronia = h("div", { class: "pila salida-panel", "aria-label": "Publicar en el Mercado" });
  const version = h("span", {});
  let elegirPestana = () => {};

  async function pintarPiezas() {
    const c = await obtener("/api/catalogo/completitud", { id });
    const presentes = new Set(c.piezas || []);
    const recomendadas = new Set(c.faltan_recomendadas || []);
    vaciar(piezas, Object.entries(PIEZAS).map(([p, nombre]) => {
      const casilla = h("input", { type: "checkbox", checked: presentes.has(p) });
      casilla.addEventListener("change", async () => {
        const accion = casilla.checked ? "agregar" : "quitar";
        if (accion === "quitar" && !(await confirmar({ titulo: `Quitar «${nombre}»`, texto: "Se borran los archivos de esta pieza en el sistema.", si: "Quitar", peligro: true }))) {
          casilla.checked = true;
          return;
        }
        try {
          const r = await enviar("/api/catalogo/pieza", { id, accion, pieza: p });
          avisar(`${nombre}: ${accion === "agregar" ? "añadida" : "quitada"}` + (r.length ? `. Pendiente: ${r.join("; ")}` : ""), r.length ? "mal" : "");
        } catch (e) { casilla.checked = !casilla.checked; throw e; }
        await recargar();
      });
      return h("label", { class: "pieza" + (presentes.has(p) ? " activa" : "") }, casilla, h("span", { texto: nombre }),
        recomendadas.has(p) ? insignia("recomendada", "nota") : null);
    }));
  }
  const archivos = await explorador(id, {
    alGuardado: async (rel) => {
      if (rel === "sistema.uxyn.json") vaciar(basico, await formularioBasico(id, recargar));
      await alCambiar();
    },
    alCambiarArchivos: async () => { await pintarPiezas(); await alCambiar(); },
  });
  async function subirVersion(nivel) {
    const v = await enviar("/api/catalogo/version", { id, nivel });
    version.textContent = v;
    avisar(`Versión ${v}. Actualiza tus proyectos para recibirla.`);
    await alCambiar();
  }
  let primera = true;
  async function recargar({ notificar = true } = {}) {
    const meta = (await catalogo(true)).find((m) => m.id === id);
    version.textContent = meta?.version || "";
    vaciar(basico, await formularioBasico(id, recargar));
    // El explorador ya cargó al crearse: la primera vez no hace falta volver a leer los archivos.
    await Promise.all([pintarPiezas(), primera ? null : archivos.recargar()]);
    primera = false;
    // Evita tormenta de pintados al montar el editor (lista + franjas en cascada).
    if (notificar) await alCambiar();
  }
  // En el Taller guiado (sin pestañas) las secciones viven en pasos: abrir un archivo lleva al paso que lo trabaja.
  const mostrarSeccion = (s, rel) => (alPedirSeccion ? alPedirSeccion(s, rel) : elegirPestana(s));
  async function abrirArchivo(rel, opciones) {
    await mostrarSeccion("archivos", rel);
    if (rel) await archivos.abrirArchivo(rel, opciones);
  }
  async function abrirDiferencias(...args) {
    await mostrarSeccion("archivos", args[0]);
    archivos.abrirDiferencias(...args);
  }

  const secciones = {
    archivos: h("div", { class: "pila" }, archivos.nodo),
    basico: h("div", { class: "pila" }, basico),
    piezas: h("div", { class: "pila" }, h("p", { class: "tenue", texto: "Activa las partes que necesita tu sistema. Las marcadas como recomendadas suelen hacer falta." }), piezas),
    version: h("div", { class: "pila" },
      h("div", { class: "fila" }, h("span", {}, "Versión local ", h("b", {}, version)), h("span", { class: "espacio" }),
        boton("Arreglo pequeño", () => subirVersion("parche"), { clase: "pequeno", titulo: "+ parche" }),
        boton("Mejora", () => subirVersion("menor"), { clase: "pequeno", titulo: "+ menor" }),
        boton("Cambio grande", () => subirVersion("mayor"), { clase: "pequeno", titulo: "+ mayor" })),
      h("p", { class: "tenue", texto: "Publicar y sincronizar están en la barra de salida del taller." })),
  };
  const ids = ["archivos", "basico", "piezas", "version"];
  const barra = pestanas(
    [["archivos", "Archivos"], ["basico", "Lo básico"], ["piezas", "Piezas"], ["version", "Versión"]],
    (s) => {
      for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== s;
    },
    pestanaInicial,
  );
  elegirPestana = (s) => {
    for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== s;
    [...barra.querySelectorAll("[role=tab]")].forEach((b, i) => b.setAttribute("aria-selected", String(ids[i] === s)));
  };
  for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== pestanaInicial;

  await recargar({ notificar: false });
  const nodo = h("div", { class: "pila editor-taller" },
    h("div", { class: "tarjeta" }, barra, ...Object.values(secciones)));
  return {
    nodo,
    rutaActual: () => archivos.rutaActual(),
    textarea: archivos.area,
    secciones,
    version,
    subirVersion,
    recargar,
    abrirPestana: elegirPestana,
    abrirArchivo,
    abrirDiferencias,
    haySinGuardar: archivos.haySinGuardar,
    panelPublicar: sincronia,
    mostrarPublicar: () => publicarEnMercado(id, sincronia),
  };
}

/** Diálogo para crear un sistema: con lo mínimo (esqueleto) o desde una especificación. Devuelve el id creado. */
/** Diálogo «Crear sistema». Devuelve el id creado, o { id, conversacion } si lo creó el agente; null si se cancela. */

export { crearSistema };
