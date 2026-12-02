// Crear un sistema con el agente (igual que en el Creador web): la persona cuenta su idea y/o adjunta archivos de
// texto; el agente crea el borrador y deja el contenido como propuestas. El panel lo trae a este equipo.

import { enviar, obtener } from "../api.js";
import { h, vaciar, boton, avisar, icono } from "../ui.js";
import { anotar } from "../registro.js";
import { ayudaSinIA, mensajeAgente, nuevoIdProgreso, trabajando } from "./agente-chat.js";
import { agruparAdjuntos, describirAdjuntos, leerAdjuntos, leerZip, prioridad } from './creador-inicio.adjuntos.js';

export const MAX_ADJUNTOS = 80;
export const MAX_CARACTERES_ADJUNTO = 100_000;
export const MAX_CARACTERES_ADJUNTOS = 200_000;

const CARPETAS_BASURA = new Set([".git", ".hg", ".svn", "node_modules", "__MACOSX", "__pycache__", ".venv", "venv",
  ".idea", ".vscode", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".next", ".cache"]);
const ARCHIVOS_BASURA = /(?:^|\/)(?:\.DS_Store|Thumbs\.db|desktop\.ini|\._[^/]*|[^/]*~|[^/]*\.(?:swp|pyc|pyo))$/i;

/** ¿Se ignora esta ruta? (.git, node_modules, basura del sistema operativo). Igual que en la web y el servidor. */
export function esBasura(ruta) {
  return String(ruta).split("/").some((p) => CARPETAS_BASURA.has(p)) || ARCHIVOS_BASURA.test(ruta);
}

export const PREFIJO_CREAR = "Quiero crear un sistema de gobernanza para agentes de IA. Créalo ahora completo e implementado (núcleo con contenido real, proceso por fases, skills y ejemplos, como propuestas que reviso) a partir de esta idea:";
export const DESDE_ARCHIVOS = "Completa el sistema a partir de mis archivos.";
/** Mensaje para uxyn tras importar los adjuntos sin pérdidas (kit 1.6.0): el material ya está en el borrador. */
export function prefijoImportado(id, modo) {
  const que = modo === "adaptar"
    ? "ya era un sistema: conserva todo y solo añade o adapta el núcleo"
    : "es un sistema nuevo a partir de mis archivos";
  return `Importé mis archivos sin pérdidas en el sistema «${id}» (${que}). Mi material es la sustancia: no lo resumas ni lo reescribas; muévelo a su pieza si hace falta y completa lo que falte hasta que pase «implementado».`;
}
export const EJEMPLOS = [
  ["Revisión de código", "Gobernanza de revisión de código con IA: pruebas obligatorias, explicar riesgos, rechazar secretos y nunca tocar producción."],
  ["Soporte con IA", "Agente de atención al cliente: tono amable, qué puede prometer, cuándo escalar a una persona y qué datos no puede pedir."],
  ["Publicación de contenido", "Agente que prepara publicaciones: quién aprueba, tono de marca, fuentes permitidas y qué no se publica nunca."],
];

const estricto = new TextDecoder("utf-8", { fatal: true });


/** Orden de interés para el agente: documentos, configuración, código, el resto (igual que en la web). */


/** Lee un .zip en el navegador: { archivos: [{ ruta, datos }], ignorados } sin descomprimir .git ni node_modules. */

/**
 * Lee archivos elegidos (sueltos, de una carpeta o dentro de un .zip) como adjuntos de texto, sin pasarse de los límites.
 * Devuelve { añadidos, rechazados: [{ nombre, motivo }], ignorados, zips: [{ nombre, tomados, total }] }.
 */

/** Resumen en lenguaje llano de lo que se tomó y lo que se dejó fuera (el mismo texto que en la web). */

/** Agrupa los adjuntos para enseñarlos: los de un mismo .zip o carpeta van juntos. [{ clave, archivos }] */

/**
 * Caja para escribirle al agente (igual que en la web): texto, archivos adjuntos (sueltos, una carpeta o un .zip,
 * también arrastrándolos) y el botón principal a la derecha. Ctrl+Enter pulsa ese botón.
 * Devuelve { nodo, textarea, adjuntos(), vaciar(), ponerAccion(boton) }.
 */
export function cajaAgente({ etiqueta, placeholder = "", filas = 4, textarea, ocultarEtiqueta = true } = {}) {
  let adjuntos = [];
  let accion = null;
  const area = textarea || h("textarea", { rows: filas, maxlength: 6000 });
  area.classList.add("caja-agente-texto");
  if (placeholder) area.placeholder = placeholder;
  area.setAttribute("aria-label", etiqueta);
  const titulo = h("span", { class: ocultarEtiqueta ? "solo-lector" : "caja-agente-etiqueta", texto: etiqueta });
  const lista = h("ul", { class: "chips", "aria-label": "Archivos adjuntos", hidden: true });
  const meta = h("span", { class: "caja-agente-meta", texto: "También puedes arrastrar archivos aquí" });
  const nota = h("p", { class: "caja-agente-nota", role: "status", hidden: true });
  const archivos = h("input", { type: "file", multiple: true, hidden: true });
  const carpeta = h("input", { type: "file", multiple: true, hidden: true, webkitdirectory: "" });
  const hueco = h("span", { class: "caja-agente-accion" });
  const caja = h("div", { class: "caja-agente" });

  function pintar() {
    vaciar(lista, agruparAdjuntos(adjuntos).map((g) => h("li", { class: "chip", title: g.archivos.map((a) => a.nombre).join("\n") },
      h("span", { class: "chip-nombre", texto: g.archivos.length > 1 || g.clave !== g.archivos[0].nombre ? `${g.clave} · ${g.archivos.length} ${g.archivos.length === 1 ? "archivo" : "archivos"}` : g.clave }),
      h("button", { type: "button", class: "chip-quitar", "aria-label": `Quitar ${g.clave}`, title: "Quitar",
        onclick: () => { adjuntos = adjuntos.filter((x) => !g.archivos.includes(x)); pintar(); } }, icono("cerrar")))),
    agruparAdjuntos(adjuntos).length > 1 ? h("li", {}, h("button", { type: "button", class: "enlace", texto: "Quitar todos", onclick: () => { adjuntos = []; nota.hidden = true; pintar(); } })) : null);
    lista.hidden = !adjuntos.length;
    const caracteres = adjuntos.reduce((n, a) => n + a.contenido.length, 0);
    meta.textContent = adjuntos.length
      ? `${adjuntos.length} ${adjuntos.length === 1 ? "archivo" : "archivos"} · ${Math.ceil(caracteres / 1000)} de 200 mil caracteres`
      : "También puedes arrastrar archivos aquí";
  }
  async function añadir(elegidos) {
    const lista = Array.from(elegidos || []);
    if (!lista.length) return;
    meta.textContent = "Leyendo archivos…";
    try {
      const r = await leerAdjuntos(lista, adjuntos);
      adjuntos = [...adjuntos, ...r.añadidos];
      const texto = describirAdjuntos(r);
      nota.textContent = texto;
      nota.hidden = !texto;
    } catch (e) {
      nota.textContent = `No se pudieron leer los archivos: ${e.message || e}`;
      nota.hidden = false;
    }
    pintar();
  }
  for (const entrada of [archivos, carpeta]) entrada.addEventListener("change", async () => { await añadir(entrada.files); entrada.value = ""; });
  caja.addEventListener("dragover", (e) => { e.preventDefault(); caja.classList.add("encima"); });
  caja.addEventListener("dragleave", () => caja.classList.remove("encima"));
  caja.addEventListener("drop", (e) => { e.preventDefault(); caja.classList.remove("encima"); añadir(e.dataTransfer.files); });
  area.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && accion) { e.preventDefault(); accion.click(); } });
  const pastilla = (texto, icon, titulo, alPulsar) => h("button", { type: "button", class: "pastilla", title: titulo, onclick: alPulsar }, icono(icon), h("span", { texto }));
  caja.append(area, lista,
    h("div", { class: "caja-agente-barra" },
      pastilla("Archivos o .zip", "subir", "Documentos, notas, código o un .zip (se toman sus archivos de texto)", () => archivos.click()),
      pastilla("Carpeta", "carpeta", "Una carpeta entera (se ignoran .git y node_modules)", () => carpeta.click()),
      meta, h("span", { class: "espacio" }), hueco),
    archivos, carpeta);
  pintar();
  return {
    nodo: h("div", { class: "pila caja-agente-envoltorio" }, h("label", { class: "pila" }, titulo), caja, nota),
    textarea: area,
    adjuntos: () => adjuntos,
    vaciar: () => { adjuntos = []; nota.hidden = true; pintar(); },
    ponerAccion: (b) => { accion = b; vaciar(hueco, b); },
    ponerEtiqueta: (t) => { titulo.textContent = t; area.setAttribute("aria-label", t); },
  };
}

/**
 * «Crea un sistema con el agente». `alCrear(id, respuesta)` se llama cuando el agente ha creado el sistema y el panel
 * lo ha traído. Si el agente pregunta algo, la conversación sigue aquí. Con `conBoton: false` lo dispara `crear()`.
 */
export function inicioConAgente({ alCrear, alAntesDeCrear = null, alDespuesDeCrear = null, conBoton = true, cabecera = true } = {}) {
  let conversacion = null;
  const respuestas = h("div", { class: "pila conversacion", role: "log", "aria-live": "polite", hidden: true });
  const caja = cajaAgente({ etiqueta: "Tu idea", placeholder: "¿Qué quieres que sigan tus agentes? Por ejemplo: «Que revisen los pull requests de mi equipo, que no aprueben sin pruebas y que nunca toquen producción»." });
  const idea = caja.textarea;
  const ejemplos = h("div", { class: "fila ejemplos", role: "group", "aria-label": "Prueba con" },
    h("span", { class: "tenue", texto: "Prueba con:" }),
    EJEMPLOS.map(([corto, texto]) => h("button", { type: "button", class: "ejemplo", texto: corto, title: texto, onclick: () => { idea.value = texto; idea.focus(); } })));
  const zonaEspera = h("div", {});
  const avisoIA = h("div", { class: "aviso-sin-ia" });
  let fallo = null;
  let importado = null;

  async function crear() {
    const texto = idea.value.trim();
    const archivos = caja.adjuntos();
    if (texto.length < 10 && !archivos.length) {
      avisar("Cuenta tu idea (al menos una frase) o adjunta archivos", "mal");
      return false;
    }
    if (alAntesDeCrear) await alAntesDeCrear({ idea: texto, adjuntos: archivos.map((a) => a.nombre) });
    let mensaje = texto || DESDE_ARCHIVOS;
    if (fallo) { fallo.remove(); fallo = null; }
    // Con archivos, primero se importan SIN PÉRDIDAS (byte a byte, al catálogo de este equipo); uxyn trabaja sobre el
    // sistema importado en vez de reescribir el material desde el chat.
    if (!conversacion && archivos.length && !importado) {
      try {
        importado = await enviar("/api/catalogo/importar", {
          archivos: archivos.map((a) => ({ ruta: a.nombre, contenido: a.contenido })), aplicar: true, modo: "auto",
        });
      } catch (e) {
        anotar({ nivel: "error", origen: "creador", titulo: "No se pudieron importar los archivos", detalle: e.message || String(e) });
        avisar(`No se pudieron importar tus archivos: ${e.message || e}`, "mal");
        return false;
      }
      const pres = importado.preservacion || {};
      anotar({ nivel: "info", origen: "creador", titulo: `Importado sin pérdidas: ${importado.id}`, datos: { modo: importado.modo, preservacion: pres.resumen } });
      zonaEspera.before(mensajeAgente(`Tus archivos ya están en «${importado.id}»: ${pres.resumen || "importados"}. `
        + (importado.modo === "adaptar" ? "Ya era un sistema: solo se añade o adapta el núcleo." : "uxyn completa lo que falta sin resumir tu material.")));
    }
    if (importado && !conversacion) mensaje = `${prefijoImportado(importado.id, importado.modo)}\n\n${texto}`.trim();
    anotar({
      nivel: "info", origen: "agente", titulo: conversacion ? "Turno uxyn (seguir creación)" : "Turno uxyn (crear sistema)",
      datos: { adjuntos: archivos.length, charsIdea: mensaje.length, conversacion },
    });
    const espera = trabajando({ pista: "uxyn está creando tu sistema. Suele tardar menos de un minuto." });
    const progreso = nuevoIdProgreso();
    zonaEspera.append(espera.nodo);
    espera.seguir(progreso);
    try {
      let r;
      try {
        r = importado
          ? await enviar("/api/agente/turno", { mensaje, conversacion, id: importado.id, progreso })
          : await enviar("/api/agente/turno", { mensaje: conversacion ? mensaje : `${PREFIJO_CREAR}\n\n${mensaje}`, conversacion, adjuntos: archivos, progreso });
      } catch (e) {
        anotar({ nivel: "error", origen: "agente", titulo: "Turno uxyn falló al crear", detalle: e.message || String(e) });
        if (importado && alCrear) {
          // El material ya está a salvo en el catálogo: se abre aunque uxyn no haya podido seguir.
          avisar(`«${importado.id}» se importó sin pérdidas; uxyn no pudo seguir: ${e.message || e}`, "mal");
          await alCrear(importado.id, { importado });
          return importado.id;
        }
        // El texto y los adjuntos siguen en la caja: «Reintentar» repite el mismo envío.
        fallo = mensajeAgente(e.message || String(e), { error: true, extra: [ayudaSinIA(e.message, e.codigo), e.codigo === "uxyn_sin_ia" ? null : h("div", { class: "fila" }, boton("Reintentar", crear, { clase: "pequeno", icono: "deshacer" }))] });
        zonaEspera.after(fallo);
        return false;
      }
      conversacion = r.conversacion;
      if (r.borrador) {
        if (r.error_al_traer || r.conflicto_al_traer) {
          anotar({
            nivel: "error", origen: "creador",
            titulo: `Borrador «${r.borrador}» en la cuenta, pero no en este equipo`,
            detalle: r.error_al_traer || "conflicto al traer",
            datos: { borrador: r.borrador, traido: r.traido, conversacion: r.conversacion },
          });
          avisar(`El sistema se creó en tu cuenta, pero no se pudo traer a este equipo: ${r.error_al_traer || "cambió aquí también"}`, "mal");
        } else {
          anotar({
            nivel: "info", origen: "creador",
            titulo: `Sistema traído al catálogo local: ${r.traido || r.borrador}`,
            datos: { borrador: r.borrador, traido: r.traido, conversacion: r.conversacion, propuestas: r.propuestas },
          });
          avisar("Sistema creado. Revisa «Por revisar» para aceptar o corregir.");
        }
        if (alCrear) await alCrear(r.traido || r.borrador, r);
        return r.traido || r.borrador;
      }
      anotar({
        nivel: "aviso", origen: "agente", titulo: "uxyn respondió sin crear borrador aún",
        datos: { conversacion: r.conversacion, propuestas: r.propuestas },
      });
      respuestas.hidden = false;
      respuestas.append(h("div", { class: "mensaje tuyo", texto: mensaje }), mensajeAgente(r.respuesta, { acciones: r.acciones }));
      respuestas.scrollTop = respuestas.scrollHeight;
      idea.value = "";
      caja.vaciar();
      caja.ponerEtiqueta("Tu respuesta");
      ejemplos.hidden = true;
      return false;
    } finally {
      espera.parar();
      if (alDespuesDeCrear) await alDespuesDeCrear();
    }
  }
  if (conBoton) caja.ponerAccion(boton("Crear con uxyn", crear, { clase: "primario", icono: "flecha" }));
  const nodo = h("div", { class: "pila inicio-agente" },
    cabecera ? h("div", { class: "inicio-agente-cabecera" },
      h("span", { class: "inicio-agente-insignia", "aria-hidden": "true" }, icono("creador")),
      h("div", {}, h("h3", { texto: "Empezar con uxyn" }),
        h("p", { class: "tenue", texto: "Idea → sistema completo. Archivos, carpeta o zip → se importan sin pérdidas y uxyn completa el núcleo. Tú aceptas en «Por revisar»." }))) : null,
    respuestas, zonaEspera, avisoIA, caja.nodo, ejemplos);
  // Contrato uxyn 2: si la cuenta no tiene ninguna IA, se explica antes de escribir (y no tras un error).
  void obtener("/api/agente/info").then((info) => {
    if (info?.ia && info.ia.disponible === false) vaciar(avisoIA, ayudaSinIA("", "uxyn_sin_ia", { breve: true }));
  }).catch(() => { /* sin información: los errores del turno lo explican */ });
  return { nodo, crear };
}

export { prioridad, leerZip, leerAdjuntos, describirAdjuntos, agruparAdjuntos };
