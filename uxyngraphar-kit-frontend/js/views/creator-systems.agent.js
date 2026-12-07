/** workshop.agent - installs the start screen, the open-system view and suggestions on the state `s`.
 * The `s.*` members are the creator-systems family state contract (set in creator-systems.js). */
import { catalogo, obtener, enviar } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { visorBorradorWeb } from "./file-editor.js";
import { record } from "../log.js";
import { editorSistema } from "./creator-editor.js";
import { sincronizarBorrador, panelSugerencias } from "./creator.js";
import { PASOS, pasoDeArchivo } from "./creator-systems.steps.js";
import { t } from "../i18n/index.js";

export function instalar_agente(s) {

function pintarInicio() {
    const alternativa = (ic, titulo, texto, accion) => h("button", { type: "button", class: "empezar-alternativa", onclick: accion },
      h("span", { class: "empezar-icono", "aria-hidden": "true" }, icon(ic)),
      h("span", { class: "empezar-alternativa-texto" }, h("b", { text: titulo }), h("span", { class: "tenue", text: texto })));
    const abrirWeb = () => {
      const base = (typeof location !== "undefined" && location.origin) || "https://app.uxyngraphar.com";
      try { window.open("https://app.uxyngraphar.com", "_blank", "noopener,noreferrer"); } catch { /* */ }
      notify(t("csw.uxyn_on_web_notice"));
    };
    vaciar(s.zonaSistema,
      h("section", { class: "taller-empezar", "aria-label": t("csg.new_system_aria") },
        h("div", { class: "tarjeta" },
          h("div", { class: "empezar-cabecera" },
            h("span", { class: "empezar-icono", "aria-hidden": "true" }, icon("creador")),
            h("div", {},
              h("h2", { text: t("csg.create_title") }),
              h("p", { class: "tenue", text: t("csg.create_text") }))),
          h("div", { class: "empezar-otras", style: "margin-top:12px" },
            alternativa("conexiones", t("csg.connect_agent"), t("csg.connect_agent_text"), () => s.ir("agentes")),
            alternativa("chat", t("csg.create_web"), t("csg.create_web_text"), abrirWeb),
            alternativa("subirArchivo", t("cce.mode.import"), t("cce.mode.import_text"), () => s.nuevoConAsistente("importar")),
            alternativa("mas", t("cce.mode.skeleton"), t("cce.mode.skeleton_text"), () => s.nuevoConAsistente("esqueleto")),
            h("button", { type: "button", class: "enlace tenue empezar-spec", text: t("csg.have_spec"), onclick: () => s.nuevoConAsistente("spec") })))),
      h("section", { class: "taller-ruta-resumen", "aria-label": t("csg.how_built_aria") },
        h("h2", { text: t("csg.how_built") }),
        h("ol", { class: "ruta-resumen" }, PASOS.map((p, i) => h("li", {},
          h("span", { class: "ruta-numero", "aria-hidden": "true", text: String(i + 1) }),
          h("span", { class: "ruta-texto" }, h("b", { text: p.titulo }), h("span", { class: "tenue", text: p.lema })))))),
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
      record({
        nivel: "aviso", origen: "creador",
        titulo: t("csg.log.not_local", { id: s.idAbierto }),
        datos: { id: s.idAbierto },
      });
      s.abierto = null;
      const donde = await s.dondeEsta(s.idAbierto);
      let enPapelera = null;
      try { enPapelera = (await obtener("/api/my-systems/trash")).find((e) => e.id === s.idAbierto && !e.choca) || null; } catch { /* */ }
      const traer = async () => {
        await sincronizarBorrador("bajar", s.idAbierto, s.zonaSalidaDetalle, async (r) => {
          s.cache.cat = null;
          await s.catLocal(true);
          s.abrir(r?.slug || r?.id || s.idAbierto);
        });
      };
      clear(s.zonaCabecera,
        h("div", { class: "cabecera-sistema-titulo" },
          h("a", { class: "volver-taller tenue", href: "#/creador", text: t("csl.back_to_workshop") }),
          h("h1", { text: s.idAbierto })),
        h("div", { class: "fila cabecera-sistema-acciones" }, s.interruptorAgente));
      vaciar(s.zonaSistema,
        h("div", { class: "tarjeta pila solo-web" },
          h("h2", { text: donde.enWeb ? t("csg.web_not_device", { id: s.idAbierto }) : t("csg.not_device", { id: s.idAbierto }) }),
          h("p", { text: donde.enWeb
            ? t("csg.web_view_text")
            : t("csg.not_local_text") }),
          h("div", { class: "fila" },
            donde.enWeb ? button(t("csg.bring_to_edit"), traer, { class: "primario", icono: "descargar" }) : null,
            enPapelera ? button(t("my_systems.actions.restore_menu"), async () => {
              await enviar("/api/my-systems/restore", { entrada: enPapelera.entrada });
              s.cache.cat = null;
              await s.catLocal(true);
              notify(t("my_systems.actions.restored", { name: s.idAbierto }));
              s.abrir(s.idAbierto);
            }, { class: donde.enWeb ? "" : "primario", icono: "deshacer" }) : null,
            button(t("csg.improve_with_uxyn"), s.abrirUxyn, { icono: "chat" }),
            button(t("home.new_system"), () => s.abrir(""), { class: "fantasma" })),
          enPapelera ? h("p", { class: "tenue", text: t("csg.trashed_at", { date: String(enPapelera.eliminado || "").slice(0, 16).replace("T", " ") }) }) : null,
          s.zonaSalidaDetalle),
        s.huecoSugerencias,
        donde.enWeb ? await visorBorradorWeb(s.idAbierto, { alTraer: traer }) : null);
      return;
    }
    s.abierto = await editorSistema(s.idAbierto, {
      alCambiar: async () => {
        s.cache.cat = null;
        await s.catLocal(true);
        await s.pintarFranjas();
      },
      // Opening a file (from the guide, "To review" or the editor) jumps to the step that works it.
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
    // "Open system" from the Systems structure: jumps to the step of that file and opens it.
    const pedido = typeof s.params.archivo === "string" && s.params.archivo ? s.params.archivo : null;
    if (pedido) {
      s.pasoActual = pasoDeArchivo(pedido);
      if (s.pasoActual === "proposito") s.editorVisibleEnProposito = true;
    }
    await s.pintarFranjas();
    await s.pintarTrabajo({ abrirPrimero: !pedido });
    if (pedido) await s.abierto.abrirArchivo(pedido).catch(() => {});
  }
  s.pintarSistema = pintarSistema;

async function montarSugerencias() {
    if (!s.idAbierto) {
      clear(s.huecoSugerencias);
      s.sugerenciasApi = null;
      return;
    }
    const local = (await s.catLocal()).some((m) => m.id === s.idAbierto);
    s.sugerenciasApi = panelSugerencias(s.idAbierto, {
      soloWeb: !local,
      alAbrirEnEditor: local ? (a, p) => s.abierto?.abrirDiferencias?.(a.ruta, a.antes || "", a.despues || "", t("csg.suggestion_n", { id: p.id })) : null,
      alCambiar: async () => {
        s.cache.cat = null;
        if (!local && (await s.catLocal(true)).some((m) => m.id === s.idAbierto)) {
          // When accepted, the draft is brought to this device: it becomes editable.
          await s.pintarSistema();
          await s.montarSugerencias();
        } else if (s.abierto?.recargar) await s.abierto.recargar();
        await s.pintarFranjas();
      },
    });
    clear(s.huecoSugerencias, s.sugerenciasApi.nodo);
    await s.sugerenciasApi.refrescar();
  }
  s.montarSugerencias = montarSugerencias;

async function montarChat() {
    // 1.7.0: no uxyn chat in the kit.
    s.chatMontado = false;
    s.chatApi = null;
  }
  s.montarChat = montarChat;

async function pintarAgente() {
    if (!s.idAbierto) return;
    await s.montarSugerencias();
  }
  s.pintarAgente = pintarAgente;
}
