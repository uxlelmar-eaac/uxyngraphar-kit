/** creador-sistemas.ruta */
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

import * as _pre from "./creador-sistemas.pasos.js";
import { ZONAS, leerZonas, guardarZonas, ROL_ARCHIVO, PASOS, pasoDeArchivo, archivoDeError, resolverPasos } from "./creador-sistemas.pasos.js";

export function instalar_ruta(s) {
  const { PASO, ARCHIVOS_PROPOSITO, ARCHIVOS_REGLAS, REGLA_PERMISOS, CLAVE, CLAVE_ARCHIVADOS, guardarZonas, textoEstadoPaso, insigniasDonde, leerZonas, PASOS, ROL_ARCHIVO, ZONAS, pasoDeArchivo, archivoDeError, resolverPasos } = { ..._pre, guardarZonas: _pre.guardarZonas };
  const { } = s;

function aplicar() {
    s.zonas.sistema = true;
    const conAgente = Boolean(s.idAbierto) && s.zonas.agente;
    s.zonaAgente.hidden = !conAgente;
    s.interruptorAgente.setAttribute("aria-pressed", String(s.zonas.agente));
    s.cuerpo.dataset.zonas = conAgente ? "sistema agente" : "sistema";
    s.cuerpo.dataset.modo = s.idAbierto ? "editar" : "crear";
  }
  s.aplicar = aplicar;

async function catLocal(forzar = false) {
    if (!s.cache.cat || forzar) s.cache.cat = await catalogo(true);
    return s.cache.cat;
  }
  s.catLocal = catLocal;

async function conSesion() {
    if (s.cache.sesion === null) {
      try { s.cache.sesion = (await obtener("/api/cuenta"))?.tipo === "sesion"; }
      catch { s.cache.sesion = false; }
    }
    return s.cache.sesion;
  }
  s.conSesion = conSesion;

async function listaBorradores(forzar = false) {
    if (!s.cache.borradores || forzar) {
      if (!(await s.conSesion())) s.cache.borradores = [];
      else {
        try { s.cache.borradores = await obtener("/api/creador/borradores"); }
        catch { s.cache.borradores = []; }
      }
    }
    return s.cache.borradores || [];
  }
  s.listaBorradores = listaBorradores;

async function listaProyectos(forzar = false) {
    if (!s.cache.proyectos || forzar) {
      s.cache.proyectos = await obtener("/api/proyectos").catch(() => []);
    }
    return s.cache.proyectos || [];
  }
  s.listaProyectos = listaProyectos;

async function dondeEsta(id) {
    if (!id) return { enEquipo: false, enProyecto: [], publicado: false, enWeb: false };
    const local = (await s.catLocal()).some((m) => m.id === id);
    const proyectos = await s.listaProyectos();
    const enProyecto = proyectos
      .filter((p) => p.existe && (p.sistemas || []).includes(id))
      .map((p) => p.nombre);
    let web = false;
    let publicado = s.publicadoSesion;
    try {
      const borradores = await s.listaBorradores();
      const b = (borradores || []).find((x) => x.slug === id);
      web = !!b;
      if (b && (b.version_publicada || b.publicado)) publicado = true;
    } catch { /* sin sesión */ }
    return { enEquipo: local, enProyecto, publicado, enWeb: web };
  }
  s.dondeEsta = dondeEsta;

async function datosPasos() {
    const donde = await s.dondeEsta(s.idAbierto);
    let pendientes = null;
    try { pendientes = await obtener("/api/catalogo/pendientes", { id: s.idAbierto }); } catch { /* sin validador local */ }
    try {
      const todas = (await s.conSesion()) ? await obtener("/api/agente/propuestas", { slug: s.idAbierto }) : [];
      propuestasPendientes = filtrarPropuestasPendientes(todas).length;
    } catch {
      propuestasPendientes = 0;
    }
    return { donde, ...resolverPasos({ pendientes, propuestas: s.propuestasPendientes, enProyecto: donde.enProyecto, publicado: donde.publicado }) };
  }
  s.datosPasos = datosPasos;

async function abrirUxyn() {
    if (!s.zonas.agente) {
      s.zonas.agente = true;
      guardarZonas(s.zonas);
      s.aplicar();
    }
    if (!s.chatMontado) await s.montarChat();
  }
  s.abrirUxyn = abrirUxyn;

async function pedirAUxyn(texto) {
    await s.abrirUxyn();
    s.chatNodo?.ponerModo?.("asistente");
    const area = s.zonaAgente.querySelector("textarea");
    if (!area) return avisar("Abre uxyn para pedírselo.", "mal");
    area.value = texto;
    area.dispatchEvent(new Event("input"));
    const enviarBtn = [...s.zonaAgente.querySelectorAll("button")].find((b) => /^Enviar$/i.test((b.textContent || "").trim()));
    if (enviarBtn) enviarBtn.click();
    else area.focus();
  }
  s.pedirAUxyn = pedirAUxyn;

async function abrirSimulador() {
    await s.abrirUxyn();
    s.chatNodo?.ponerModo?.("simulador");
    s.zonaAgente.querySelector("textarea")?.focus();
  }
  s.abrirSimulador = abrirSimulador;

function irAPorRevisar() {
    const panel = s.huecoSugerencias.querySelector(".sugerencias-panel");
    if (!panel) return;
    panel.hidden = false;
    try { panel.scrollIntoView({ behavior: "smooth", block: "start" }); } catch { /* */ }
  }
  s.irAPorRevisar = irAPorRevisar;

async function elegirPaso(id, { desdeArchivo = false } = {}) {
    if (!PASO[id]) return;
    const cambia = id !== s.pasoActual;
    pasoActual = id;
    if (id === "proposito" && desdeArchivo) editorVisibleEnProposito = true;
    try {
      const q = new URLSearchParams({ id: s.idAbierto, paso: id });
      history.replaceState(null, "", `#/creador?${q}`);
    } catch { /* */ }
    s.pintarRuta();
    s.pintarAhora();
    s.pintarGuia();
    if (cambia || desdeArchivo) await s.pintarTrabajo({ abrirPrimero: !desdeArchivo });
    if (cambia && !desdeArchivo) {
      try { s.zonaRuta.scrollIntoView({ behavior: "smooth", block: "start" }); } catch { /* */ }
    }
  }
  s.elegirPaso = elegirPaso;

function pintarRuta() {
    if (!s.estadoPasos) return;
    vaciar(s.zonaRuta, h("ol", { class: "ruta-pasos" }, PASOS.map((p, i) => {
      const e = s.estadoPasos.pasos[p.id];
      const activo = p.id === s.pasoActual;
      return h("li", {},
        h("button", {
          type: "button",
          class: `ruta-paso${activo ? " activo" : ""}${e.hecho ? " hecho" : ""}${p.id === s.estadoPasos.recomendado && !activo ? " recomendado" : ""}`,
          "aria-current": activo ? "step" : null,
          onclick: () => s.elegirPaso(p.id),
        },
          h("span", { class: "ruta-numero", "aria-hidden": "true" }, e.hecho ? icono("check") : String(i + 1)),
          h("span", { class: "ruta-texto" },
            h("b", { texto: p.titulo }),
            h("span", { class: "ruta-estado", texto: textoEstadoPaso(p.id, e) }))));
    })));
  }
  s.pintarRuta = pintarRuta;

function pintarAhora() {
    if (!s.estadoPasos) return;
    const { pasos, recomendado } = s.estadoPasos;
    let tono = "";
    let titulo;
    let detalle;
    const acciones = [];
    if (s.proponiendo) {
      tono = "trabajando";
      titulo = "uxyn está trabajando";
      detalle = "Cuando termine, sus cambios aparecen en «Por revisar». Puedes seguir editando mientras tanto.";
    } else if (s.propuestasPendientes > 0) {
      tono = "revisar";
      titulo = s.propuestasPendientes === 1 ? "uxyn dejó 1 cambio por revisar" : `uxyn dejó ${s.propuestasPendientes} cambios por revisar`;
      detalle = "Míralos, corrígelos si hace falta y acéptalos o descártalos. Nada se aplica sin ti.";
      acciones.push(boton("Revisar cambios", s.irAPorRevisar, { clase: "primario", icono: "check" }));
    } else if (recomendado === "entregar") {
      tono = "listo";
      titulo = pasos.entregar.hecho ? "Tu sistema está en uso" : "Tu sistema está listo";
      detalle = pasos.entregar.hecho
        ? "Sigue afinándolo con uxyn; cuando lo mejores, sube la versión y actualiza tus proyectos."
        : "Valida sin errores. Instálalo en un proyecto, guárdalo en la web o publícalo.";
      if (s.pasoActual !== "entregar") acciones.push(boton("Ir a Entregar", () => s.elegirPaso("entregar"), { clase: "primario", icono: "flecha" }));
    } else {
      const paso = PASO[recomendado];
      const e = pasos[recomendado];
      const primero = [...e.archivos.entries()][0];
      titulo = `Paso ${PASOS.indexOf(paso) + 1} · ${paso.titulo}`;
      detalle = recomendado === "probar"
        ? (e.problemas[0]?.texto || "Todo está relleno: valida el sistema y pruébalo con el simulador.")
        : (primero ? primero[1].texto : paso.lema);
      if (s.pasoActual !== recomendado) {
        acciones.push(boton(`Ir a ${paso.titulo}`, () => s.elegirPaso(recomendado), { clase: "primario", icono: "flecha" }));
      } else if (primero && recomendado !== "probar") {
        // La guía de abajo ya ofrece «Que uxyn complete este paso»: aquí, ir directo al primer hueco.
        acciones.push(boton("Ir al primer hueco", () => s.abierto?.abrirArchivo(primero[0], primero[1].linea ? { linea: primero[1].linea } : undefined)
          .catch((x) => avisar(x.message || String(x), "mal")), { clase: "primario", icono: "editar" }));
      } else if (recomendado === "probar") {
        acciones.push(boton("Abrir el simulador", s.abrirSimulador, { clase: "primario", icono: "chat" }));
      }
    }
    vaciar(s.zonaAhora,
      h("div", { class: `ahora${tono ? ` ahora-${tono}` : ""}` },
        h("div", { class: "ahora-texto" },
          h("span", { class: "ahora-etiqueta", texto: "Ahora" }),
          h("b", { texto: titulo }),
          h("span", { class: "tenue", texto: detalle })),
        acciones.length ? h("div", { class: "fila ahora-acciones" }, acciones) : null));
    for (const b of s.zonaAhora.querySelectorAll("button")) if (s.proponiendo) b.disabled = true;
  }
  s.pintarAhora = pintarAhora;

function listaArchivosPaso(id) {
    const e = s.estadoPasos.pasos[id];
    const fijos = id === "proposito" ? ARCHIVOS_PROPOSITO : id === "reglas" ? ARCHIVOS_REGLAS : [];
    const rutas = [...new Set([...fijos, ...e.archivos.keys()])];
    if (!rutas.length) {
      return h("p", { class: "guia-vacia tenue" }, icono("check"), " Todos los archivos de este paso están completos.");
    }
    return h("ul", { class: "guia-archivos" }, rutas.map((rel) => {
      const info = e.archivos.get(rel);
      const n = info ? info.huecos || 1 : 0;
      return h("li", { class: `guia-archivo${n ? "" : " completo"}` },
        h("span", { class: "guia-archivo-marca", "aria-hidden": "true" }, n ? String(n) : icono("check")),
        h("span", { class: "guia-archivo-texto" },
          h("code", { texto: rel }),
          h("span", { class: "tenue", texto: info?.texto && n ? info.texto : (ROL_ARCHIVO[rel] || "Completo.") })),
        boton(n ? "Rellenar" : "Abrir", () => s.abierto?.abrirArchivo(rel, info?.linea ? { linea: info.linea } : undefined)
          .catch((x) => avisar(x.message || String(x), "mal")), { clase: `pequeno${n ? "" : " fantasma"}` }));
    }));
  }
  s.listaArchivosPaso = listaArchivosPaso;

function pintarGuia() {
    if (!s.estadoPasos || !s.abierto) return;
    const paso = PASO[s.pasoActual];
    const e = s.estadoPasos.pasos[s.pasoActual];
    const idx = PASOS.indexOf(paso);
    const siguiente = PASOS[idx + 1];
    const extra = [];
    if (s.pasoActual === "proposito" || s.pasoActual === "reglas" || s.pasoActual === "piezas") extra.push(s.listaArchivosPaso(s.pasoActual));
    const acciones = [];
    if (paso.pedido && s.pasoActual !== "probar" && !e.hecho) {
      acciones.push(boton("Que uxyn complete este paso", () => s.pedirAUxyn(paso.pedido), { clase: "pequeno", icono: "creador" }));
    }
    if (siguiente) acciones.push(boton(`Siguiente: ${siguiente.titulo}`, () => s.elegirPaso(siguiente.id), { clase: `pequeno${e.hecho ? " primario" : ""}`, icono: "flecha" }));
    vaciar(s.zonaGuia,
      h("section", { class: "tarjeta guia-paso", "aria-label": `Paso ${idx + 1}: ${paso.titulo}` },
        h("div", { class: "guia-cabecera" },
          h("span", { class: "guia-numero", texto: `Paso ${idx + 1} de ${PASOS.length}` }),
          h("h2", { texto: paso.titulo }),
          e.hecho ? insignia(textoEstadoPaso(s.pasoActual, e), "bien") : null),
        h("p", { class: "guia-texto", texto: paso.guia }),
        ...extra,
        acciones.length ? h("div", { class: "fila guia-acciones" }, acciones) : null));
  }
  s.pintarGuia = pintarGuia;

function tarjetaTrabajo(titulo, ...hijos) {
    return h("section", { class: "tarjeta trabajo-bloque" }, titulo ? h("h3", { texto: titulo }) : null, ...hijos);
  }
  s.tarjetaTrabajo = tarjetaTrabajo;

function trabajoProbar() {
    const e = s.estadoPasos.pasos;
    const problemas = PASOS.flatMap((p) => s.estadoPasos.pasos[p.id].problemas);
    const huecos = ["proposito", "reglas", "piezas"].reduce((n, id) => n + e[id].huecos, 0);
    const validacion = h("div", { class: "pila" },
      !huecos && !problemas.length && e.probar.hecho
        ? h("div", { class: "banda bien" }, icono("check"), " El sistema valida: no le falta nada obligatorio.")
        : h("div", { class: "pila" },
          huecos ? h("p", { texto: `Quedan ${huecos} ${huecos === 1 ? "hueco" : "huecos"} por rellenar en los pasos anteriores.` }) : null,
          problemas.length ? h("ul", { class: "lista-problemas" }, problemas.map((p) => h("li", {},
            p.rel ? h("button", { type: "button", class: "enlace", texto: p.rel,
              onclick: () => s.abierto?.abrirArchivo(p.rel).catch((x) => avisar(x.message, "mal")) }) : null,
            p.rel ? " " : null, h("span", { texto: p.rel ? p.texto.slice(p.rel.length + 1).trim() : p.texto })))) : null,
          s.estadoPasos.siguiente ? h("p", { class: "tenue", texto: `Siguiente paso del validador: ${s.estadoPasos.siguiente}` }) : null),
      h("div", { class: "fila" },
        boton("Validar de nuevo", async () => {
          s.cache.cat = null;
          await s.pintarFranjas();
          s.pintarTrabajo();
          avisar("Validación actualizada");
        }, { clase: "pequeno", icono: "check" }),
        problemas.length || huecos ? boton("Que uxyn lo corrija", () => s.pedirAUxyn(PASOS[1].pedido.replace("Completa las reglas del sistema", "Corrige lo que falta para que el sistema valide, empezando por las reglas")), { clase: "pequeno", icono: "creador" }) : null));
    return [
      s.tarjetaTrabajo("Validación", validacion),
      s.tarjetaTrabajo("Simulador",
        h("p", { class: "tenue", texto: "uxyn hace de agente que sigue tu sistema. Pídele algo que debería rechazar (por ejemplo, saltarse una regla de limites.uxyn.md) y comprueba que se niega y explica por qué." }),
        h("div", { class: "fila" },
          boton("Abrir el simulador", s.abrirSimulador, { clase: "pequeno primario", icono: "chat" }),
          boton("Pedir una revisión a uxyn", () => s.pedirAUxyn(PASO.probar.pedido), { clase: "pequeno" }))),
    ];
  }
  s.trabajoProbar = trabajoProbar;
}
