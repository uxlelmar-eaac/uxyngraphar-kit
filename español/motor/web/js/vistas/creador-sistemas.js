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

export {
  ZONAS,
  leerZonas,
  guardarZonas,
  ROL_ARCHIVO,
  PASOS,
  PASO,
  pasoDeArchivo,
  archivoDeError,
  resolverPasos
} from "./creador-sistemas.pasos.js";

import * as _pre from "./creador-sistemas.pasos.js";
import { instalar_ruta } from "./creador-sistemas.ruta.js";
import { instalar_lista } from "./creador-sistemas.lista.js";
import { instalar_agente } from "./creador-sistemas.agente.js";
import { ZONAS, leerZonas, guardarZonas, ROL_ARCHIVO, PASOS, PASO, pasoDeArchivo, archivoDeError, resolverPasos } from "./creador-sistemas.pasos.js";

export async function vista(...__args) {
  const s = {};
  s.params = __args[0];
  Object.assign(s, __args[1] || {});
  s.idAbierto = s.params.id || "";
  s.zonas = leerZonas();
  if (s.params.pedir === "notas") s.zonas.agente = true;
  s.abierto = null;
  s.propuestasPendientes = 0;
  s.proponiendo = false;
  s.chatApi = null;
  s.chatNodo = null;
  s.publicadoSesion = false;
  s.chatMontado = false;
  s.sugerenciasApi = null;
  s.pagina = null;
  s.pasoActual = PASO[s.params.paso] ? s.params.paso : null;
  s.estadoPasos = null;
  s.editorVisibleEnProposito = false;
  s.cache = { cat: null, borradores: null, proyectos: null, sesion: null, mios: null };
  s.zonaSalidaDetalle = h("div", { class: "taller-salida-detalle" });
  s.zonaLista = h("section", { class: "taller-mis-sistemas", "aria-label": "Tus sistemas" });
  s.zonaCabecera = h("div", { class: "taller-cabecera-sistema" });
  s.zonaRuta = h("nav", { class: "taller-ruta", "aria-label": "Pasos del sistema", hidden: true });
  s.zonaAhora = h("div", { class: "taller-ahora", role: "status" });
  s.zonaGuia = h("div", { class: "taller-guia-hueco" });
  s.zonaTrabajo = h("div", { class: "taller-trabajo" });
  s.zonaSistema = h("section", { class: "zona-sistema", "aria-label": "Sistema" });
  s.zonaAgente = h("aside", { class: "zona zona-agente", "aria-label": "uxyn", id: "zona-agente" });
  s.huecoSugerencias = h("div", { class: "taller-por-revisar" });
  s.cuerpo = h("div", { class: "taller", "data-modo": s.idAbierto ? "editar" : "crear" });
  s.vivo = () => Boolean(s.pagina && s.pagina.isConnected);
  s.interruptorAgente = h("button", {
      type: "button", class: "boton pequeno conmutador",
      "aria-pressed": String(s.zonas.agente), "aria-controls": "zona-agente",
      title: "Mostrar u ocultar uxyn",
    }, icono("chat"), "uxyn");
  s.interruptorAgente.addEventListener("click", async () => {
      s.zonas.agente = !s.zonas.agente;
      guardarZonas(s.zonas);
      s.aplicar();
      if (s.zonas.agente && !s.chatMontado) await s.montarChat();
    });
  instalar_ruta(s);
  instalar_lista(s);
  instalar_agente(s);
  s.abrir = (id, conversacion) => s.ir("creador", id ? { id, ...(conversacion ? { conversacion } : {}) } : null);
  s.notasPedidas = false;
  s.aplicar();
  s.cuerpo.append(s.zonaSistema, s.zonaAgente);
  s.sigueCargando = (zona) => zona.childElementCount === 1 && zona.firstElementChild?.dataset.cargando === "1";
  vaciar(s.zonaLista, h("p", { class: "tenue", "data-cargando": "1", texto: "Cargando sistemas…" }));
  vaciar(s.zonaSistema, h("p", { class: "tenue", "data-cargando": "1", texto: s.idAbierto ? "Cargando sistema…" : "Preparando…" }));
  vaciar(s.zonaAgente, h("p", { class: "tenue", texto: "uxyn" }));
  s.pagina = h("div", { class: "taller-pagina" },
      s.idAbierto ? h("div", { class: "taller-arriba" }, s.zonaCabecera, s.zonaRuta) : null,
      s.cuerpo);
  anotar({
      nivel: "info", origen: "creador",
      titulo: s.idAbierto ? `Taller abierto: ${s.idAbierto}` : "Taller abierto (nuevo sistema)",
      datos: { id: s.idAbierto || null, conversacion: s.params.conversacion || null },
    });
  void (async () => {
      await new Promise((r) => queueMicrotask(r));
      if (!s.vivo()) return;
      try {
        if (!s.idAbierto) s.pintarInicio();
        await Promise.all([s.pintarLista(), s.idAbierto ? s.pintarSistema() : null]);
        if (!s.vivo()) return;
        await s.pintarAgente();
      } catch (e) {
        if (!s.vivo()) return;
        const mensaje = e.message || String(e);
        avisar(mensaje, "mal");
        // Ninguna zona se queda en «Cargando…» para siempre: si la carga falló, lo dice y deja reintentar.
        for (const zona of [s.zonaLista, s.zonaSistema]) {
          if (!s.sigueCargando(zona)) continue;
          vaciar(zona, h("div", { class: "banda mal", role: "alert" },
            h("span", { texto: `No se pudo cargar: ${mensaje} ` }),
            h("button", { type: "button", class: "secundario", texto: "Reintentar", onclick: () => s.recargar?.() })));
        }
      }
    })();
  return s.pagina;
}
