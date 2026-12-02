/** creador-sistemas.agente */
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

export function instalar_agente(s) {
  const { PASO, ARCHIVOS_PROPOSITO, ARCHIVOS_REGLAS, REGLA_PERMISOS, CLAVE, CLAVE_ARCHIVADOS, guardarZonas, textoEstadoPaso, insigniasDonde, leerZonas, PASOS, ROL_ARCHIVO, ZONAS, pasoDeArchivo, archivoDeError, resolverPasos } = { ..._pre, guardarZonas: _pre.guardarZonas };
  const { } = s;

function pintarInicio() {
    const inicio = inicioConAgente({
      cabecera: false,
      alAntesDeCrear: async ({ idea, adjuntos }) => {
        guardarOrigen("_nuevo", { idea, adjuntos });
        proponiendo = true;
      },
      alDespuesDeCrear: async () => { proponiendo = false; },
      alCrear: async (id, r) => {
        moverOrigen("_nuevo", id);
        s.cache.cat = null;
        await s.catLocal(true);
        s.abrir(id, r.conversacion);
      },
    });
    const alternativa = (ic, titulo, texto, accion) => h("button", { type: "button", class: "empezar-alternativa", onclick: accion },
      h("span", { class: "empezar-icono", "aria-hidden": "true" }, icono(ic)),
      h("span", { class: "empezar-alternativa-texto" }, h("b", { texto: titulo }), h("span", { class: "tenue", texto })));
    vaciar(s.zonaSistema,
      h("section", { class: "taller-empezar", "aria-label": "Nuevo sistema" },
        h("div", { class: "tarjeta empezar-uxyn" },
          h("div", { class: "empezar-cabecera" },
            h("span", { class: "empezar-icono", "aria-hidden": "true" }, icono("creador")),
            h("div", {},
              h("h2", { texto: "Cuéntale a uxyn qué deben seguir tus agentes" }),
              h("p", { class: "tenue", texto: "Describe la idea o adjunta tu material. uxyn arma el sistema completo y te deja cada cambio para que lo aceptes." }))),
          inicio.nodo),
        h("div", { class: "empezar-otras" },
          h("span", { class: "empezar-o tenue", texto: "o empieza tú" }),
          alternativa("subirArchivo", "Subir tu material", "Un .zip, archivos o una carpeta con tus reglas actuales. No se pierde nada.", () => s.nuevoConAsistente("importar")),
          alternativa("mas", "Empezar desde cero", "Pones nombre y tipo; sale el esqueleto completo para rellenar paso a paso.", () => s.nuevoConAsistente("esqueleto")),
          h("button", { type: "button", class: "enlace tenue empezar-spec", texto: "¿Ya tienes la especificación JSON del generador?", onclick: () => s.nuevoConAsistente("spec") }))),
      h("section", { class: "taller-ruta-resumen", "aria-label": "Cómo se construye un sistema" },
        h("h2", { texto: "Así se construye un sistema" }),
        h("ol", { class: "ruta-resumen" }, PASOS.map((p, i) => h("li", {},
          h("span", { class: "ruta-numero", "aria-hidden": "true", texto: String(i + 1) }),
          h("span", { class: "ruta-texto" }, h("b", { texto: p.titulo }), h("span", { class: "tenue", texto: p.lema })))))),
      s.zonaLista);
  }
  s.pintarInicio = pintarInicio;

async function pintarSistema() {
    if (!s.idAbierto) {
      s.pintarInicio();
      return;
    }
    let meta = (await s.catLocal()).find((m) => m.id === s.idAbierto);
    if (!meta) {
      await new Promise((r) => setTimeout(r, 400));
      meta = (await s.catLocal(true)).find((m) => m.id === s.idAbierto);
    }
    if (!meta) {
      anotar({
        nivel: "aviso", origen: "creador",
        titulo: `«${s.idAbierto}» no está en el catálogo local`,
        datos: { id: s.idAbierto },
      });
      abierto = null;
      const donde = await s.dondeEsta(s.idAbierto);
      let enPapelera = null;
      try { enPapelera = (await obtener("/api/mis-sistemas/papelera")).find((e) => e.id === s.idAbierto && !e.choca) || null; } catch { /* */ }
      const traer = async () => {
        await sincronizarBorrador("bajar", s.idAbierto, s.zonaSalidaDetalle, async (r) => {
          s.cache.cat = null;
          await s.catLocal(true);
          s.abrir(r?.slug || r?.id || s.idAbierto);
        });
      };
      vaciar(s.zonaCabecera,
        h("div", { class: "cabecera-sistema-titulo" },
          h("a", { class: "volver-taller tenue", href: "#/creador", texto: "← Taller" }),
          h("h1", { texto: s.idAbierto })),
        h("div", { class: "fila cabecera-sistema-acciones" }, s.interruptorAgente));
      vaciar(s.zonaSistema,
        h("div", { class: "tarjeta pila solo-web" },
          h("h2", { texto: donde.enWeb ? `«${s.idAbierto}» está en la web, no en este equipo` : `«${s.idAbierto}» no está en este equipo` }),
          h("p", { texto: donde.enWeb
            ? "Abajo ves TODOS sus archivos tal como están en la web. Para editarlos aquí, tráelo: se copia a tu catálogo local y la web no cambia."
            : "No está en tu catálogo local." }),
          h("div", { class: "fila" },
            donde.enWeb ? boton("Traer de la web para editar", traer, { clase: "primario", icono: "descargar" }) : null,
            enPapelera ? boton("Restaurar de la papelera", async () => {
              await enviar("/api/mis-sistemas/restaurar", { entrada: enPapelera.entrada });
              s.cache.cat = null;
              await s.catLocal(true);
              avisar(`«${s.idAbierto}» restaurado de la papelera`);
              s.abrir(s.idAbierto);
            }, { clase: donde.enWeb ? "" : "primario", icono: "deshacer" }) : null,
            boton("Mejorar con uxyn", s.abrirUxyn, { icono: "chat" }),
            boton("Nuevo sistema", () => s.abrir(""), { clase: "fantasma" })),
          enPapelera ? h("p", { class: "tenue", texto: `Lo eliminaste de este equipo el ${String(enPapelera.eliminado || "").slice(0, 16).replace("T", " a las ")}; sigue en la papelera.` }) : null,
          s.zonaSalidaDetalle),
        s.huecoSugerencias,
        donde.enWeb ? await visorBorradorWeb(s.idAbierto, { alTraer: traer }) : null);
      return;
    }
    abierto = await editorSistema(s.idAbierto, {
      alCambiar: async () => {
        s.cache.cat = null;
        await s.catLocal(true);
        await s.pintarFranjas();
      },
      // Abrir un archivo (desde la guía, «Por revisar» o el editor) lleva al paso que lo trabaja.
      alPedirSeccion: async (seccion, rel) => {
        if (seccion !== "archivos") return;
        const paso = rel ? pasoDeArchivo(rel) : (s.pasoActual === "proposito" || s.pasoActual === "reglas" ? s.pasoActual : "piezas");
        const enEditor = s.pasoActual === "reglas" || s.pasoActual === "piezas" || (s.pasoActual === "proposito" && s.editorVisibleEnProposito);
        if (paso !== s.pasoActual || !enEditor) await s.elegirPaso(paso, { desdeArchivo: true });
        await new Promise((r) => requestAnimationFrame(r));
        s.zonaTrabajo.querySelector(".trabajo-editor")?.scrollIntoView({ behavior: "smooth", block: "start" });
      },
    });
    if (s.pagina && !s.pagina.isConnected) return;
    s.zonaRuta.hidden = false;
    vaciar(s.zonaSistema, s.zonaAhora, s.huecoSugerencias, s.zonaGuia, s.zonaTrabajo);
    // «Abrir en el Taller» desde la estructura de Mis sistemas: entra en el paso de ese archivo y lo abre.
    const pedido = typeof s.params.archivo === "string" && s.params.archivo ? s.params.archivo : null;
    if (pedido) {
      pasoActual = pasoDeArchivo(pedido);
      if (s.pasoActual === "proposito") editorVisibleEnProposito = true;
    }
    await s.pintarFranjas();
    await s.pintarTrabajo({ abrirPrimero: !pedido });
    if (pedido) await s.abierto.abrirArchivo(pedido).catch(() => {});
  }
  s.pintarSistema = pintarSistema;

async function montarSugerencias() {
    if (!s.idAbierto) {
      vaciar(s.huecoSugerencias);
      sugerenciasApi = null;
      return;
    }
    const local = (await s.catLocal()).some((m) => m.id === s.idAbierto);
    sugerenciasApi = panelSugerencias(s.idAbierto, {
      soloWeb: !local,
      alAbrirEnEditor: local ? (a, p) => s.abierto?.abrirDiferencias?.(a.ruta, a.antes || "", a.despues || "", `Sugerencia #${p.id}`) : null,
      alCambiar: async () => {
        s.cache.cat = null;
        if (!local && (await s.catLocal(true)).some((m) => m.id === s.idAbierto)) {
          // Al aceptar, el borrador se trae a este equipo: ya se puede editar.
          await s.pintarSistema();
          await s.montarSugerencias();
        } else if (s.abierto?.recargar) await s.abierto.recargar();
        await s.pintarFranjas();
      },
    });
    vaciar(s.huecoSugerencias, s.sugerenciasApi.nodo);
    await s.sugerenciasApi.refrescar();
  }
  s.montarSugerencias = montarSugerencias;

async function montarChat() {
    if (s.chatMontado || !s.vivo() || !s.idAbierto) return;
    chatMontado = true;
    if (!s.sugerenciasApi) await s.montarSugerencias();
    chatNodo = await chatAgente(
      () => (s.abierto ? { id: s.idAbierto, rutaActual: s.abierto.rutaActual, textarea: s.abierto.textarea, recargar: s.abierto.recargar } : null),
      {
        conversacionInicial: Number(s.params.conversacion) || null,
        slugInicial: s.idAbierto || null,
        sugerencias: s.sugerenciasApi,
        alProponer: async () => {
          proponiendo = false;
          await s.pintarFranjas();
        },
        alEmpezarTurno: async () => {
          proponiendo = true;
          s.pintarAhora();
        },
        alTerminarTurno: async () => {
          proponiendo = false;
          if (s.abierto?.recargar) await s.abierto.recargar({ notificar: false });
          await s.pintarFranjas();
        },
      });
    chatApi = { pedir: s.pedirAUxyn };
    const plegar = boton("", () => s.interruptorAgente.click(), { clase: "pequeno fantasma solo-icono", icono: "cerrar", titulo: "Ocultar uxyn" });
    plegar.setAttribute("aria-label", "Ocultar uxyn");
    vaciar(s.zonaAgente,
      h("div", { class: "fila separada zona-agente-cabecera" }, h("h2", {}, icono("chat"), " uxyn"), plegar),
      s.chatNodo);
    // Desde «Revisar archivos»: «Pedir a uxyn que use mis notas» llega aquí y se lo pide una sola vez.
    if (s.params.pedir === "notas" && !s.notasPedidas) {
      notasPedidas = true;
      try { history.replaceState(null, "", `#/creador?${new URLSearchParams({ id: s.idAbierto })}`); } catch { /* */ }
      void s.chatNodo.usarNotas?.();
    }
  }
  s.montarChat = montarChat;

async function pintarAgente() {
    if (!s.idAbierto) return;
    await s.montarSugerencias();
    if (s.zonas.agente) await s.montarChat();
    else {
      chatMontado = false;
      chatApi = { pedir: s.pedirAUxyn };
    }
  }
  s.pintarAgente = pintarAgente;
}
