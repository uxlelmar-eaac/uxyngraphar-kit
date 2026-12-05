// Workshop facade: shared state `s` + installed family modules (path, list, agent).

import { catalogo, obtener } from "../api.js";
import { h, clear, notify, icon } from "../ui.js";
import { record } from "../log.js";
import { t } from "../i18n/index.js";
import { PASO, leerZonas } from "./creator-systems.steps.js";
import { instalar_ruta } from "./creator-systems.path.js";
import { instalar_lista } from "./creator-systems.list.js";
import { instalar_agente } from "./creator-systems.agent.js";

export {
  ZONAS,
  leerZonas,
  guardarZonas,
  ROL_ARCHIVO,
  PASOS,
  PASO,
  pasoDeArchivo,
  archivoDeError,
  resolverPasos,
} from "./creator-systems.steps.js";

export async function vista(...__args) {
  const s = {};
  s.params = __args[0];
  Object.assign(s, __args[1] || {});
  // Local systems are edited in Agents; the workshop only creates or views web-only drafts.
  if (s.params.id) {
    const locales = await catalogo(true).catch(() => []);
    if (locales.some((m) => m.id === s.params.id)) {
      s.ir("editor", { sistema: s.params.id });
      return h("p", { class: "tenue", text: t("csw.opening_in_agents") });
    }
  }
  s.idAbierto = s.params.id || "";
  s.zonas = leerZonas();
  s.zonas.agente = false; // 1.7.0: uxyn no longer lives in the kit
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
  s.zonaLista = h("section", { class: "taller-mis-sistemas", "aria-label": t("csw.your_systems") });
  s.zonaCabecera = h("div", { class: "taller-cabecera-sistema" });
  s.zonaRuta = h("nav", { class: "taller-ruta", "aria-label": t("csw.system_steps"), hidden: true });
  s.zonaAhora = h("div", { class: "taller-ahora", role: "status" });
  s.zonaGuia = h("div", { class: "taller-guia-hueco" });
  s.zonaTrabajo = h("div", { class: "taller-trabajo" });
  s.zonaSistema = h("section", { class: "zona-sistema", "aria-label": t("csw.zone_system") });
  s.zonaAgente = h("aside", { class: "zona zona-agente", "aria-label": t("csw.zone.agent"), id: "zona-agente", hidden: true });
  s.huecoSugerencias = h("div", { class: "taller-por-revisar" });
  s.cuerpo = h("div", { class: "taller", "data-modo": s.idAbierto ? "editar" : "crear" });
  s.vivo = () => Boolean(s.pagina && s.pagina.isConnected);
  s.interruptorAgente = h("button", {
      type: "button", class: "boton pequeno",
      title: t("csw.uxyn_on_web"),
    }, icon("chat"), t("csw.uxyn_on_web_short"));
  s.interruptorAgente.addEventListener("click", () => {
      try { window.open("https://app.uxyngraphar.com", "_blank", "noopener,noreferrer"); } catch { /* */ }
      notify(t("csw.uxyn_on_web_notice"));
    });
  instalar_ruta(s);
  instalar_lista(s);
  instalar_agente(s);
  s.abrir = (id) => (id ? s.ir("editor", { sistema: id }) : s.ir("creador"));
  s.abrirUxyn = () => s.interruptorAgente.click();
  s.notasPedidas = false;
  s.aplicar();
  s.cuerpo.append(s.zonaSistema);
  s.sigueCargando = (zona) => zona.childElementCount === 1 && zona.firstElementChild?.dataset.cargando === "1";
  clear(s.zonaLista, h("p", { class: "tenue", "data-cargando": "1", text: t("csw.loading_systems") }));
  clear(s.zonaSistema, h("p", { class: "tenue", "data-cargando": "1", text: s.idAbierto ? t("csw.loading_system") : t("csw.preparing") }));
  s.pagina = h("div", { class: "taller-pagina" },
      s.idAbierto ? h("div", { class: "taller-arriba" }, s.zonaCabecera, s.zonaRuta) : null,
      s.cuerpo);
  record({
      nivel: "info", origen: "creador",
      titulo: s.idAbierto ? t("csw.log.opened", { id: s.idAbierto }) : t("csw.log.create"),
      datos: { id: s.idAbierto || null },
    });
  void (async () => {
      await new Promise((r) => queueMicrotask(r));
      if (!s.vivo()) return;
      try {
        if (!s.idAbierto) s.pintarInicio();
        await Promise.all([s.pintarLista(), s.idAbierto ? s.pintarSistema() : null]);
        if (!s.vivo()) return;
        // No uxyn chat in the kit: only local suggestions if they apply.
        if (s.idAbierto && s.montarSugerencias) await s.montarSugerencias();
      } catch (e) {
        if (!s.vivo()) return;
        const mensaje = e.message || String(e);
        notify(mensaje, "mal");
        // No zone stays in "Loading..." forever: if the load failed, it says so and lets you retry.
        for (const zona of [s.zonaLista, s.zonaSistema]) {
          if (!s.sigueCargando(zona)) continue;
          clear(zona, h("div", { class: "banda mal", role: "alert" },
            h("span", { text: t("csw.load_failed", { error: mensaje }) }),
            h("button", { type: "button", class: "secundario", text: t("common.retry"), onclick: () => s.recargar?.() })));
        }
      }
    })();
  return s.pagina;
}
