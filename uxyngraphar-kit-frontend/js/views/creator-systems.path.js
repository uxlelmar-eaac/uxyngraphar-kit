/** workshop.path - installs the step path, the now banner and the test workbench on the shared state `s`.
 * The `s.*` members are the creator-systems family state contract (set in creator-systems.js). */
import { catalogo, obtener, enviar } from "../api.js";
import { h, clear, button, badge, icon, notify } from "../ui.js";
import { filtrarPropuestasPendientes } from "./creator.js";
import { t } from "../i18n/index.js";
import { PASO, ARCHIVOS_PROPOSITO, ARCHIVOS_REGLAS, PASOS, ROL_ARCHIVO, textoEstadoPaso, insigniasDonde, guardarZonas, resolverPasos } from "./creator-systems.steps.js";


export function instalar_ruta(s) {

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
      try { s.cache.sesion = (await obtener("/api/account"))?.tipo === "sesion"; }
      catch { s.cache.sesion = false; }
    }
    return s.cache.sesion;
  }
  s.conSesion = conSesion;

async function listaBorradores(forzar = false) {
    if (!s.cache.borradores || forzar) {
      if (!(await s.conSesion())) s.cache.borradores = [];
      else {
        try { s.cache.borradores = await obtener("/api/creator/drafts"); }
        catch { s.cache.borradores = []; }
      }
    }
    return s.cache.borradores || [];
  }
  s.listaBorradores = listaBorradores;

async function listaProyectos(forzar = false) {
    if (!s.cache.proyectos || forzar) {
      s.cache.proyectos = await obtener("/api/projects").catch(() => []);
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
    } catch { /* no session */ }
    return { enEquipo: local, enProyecto, publicado, enWeb: web };
  }
  s.dondeEsta = dondeEsta;

async function datosPasos() {
    const donde = await s.dondeEsta(s.idAbierto);
    let pendientes = null;
    try { pendientes = await obtener("/api/catalog/pending", { id: s.idAbierto }); } catch { /* sin validador local */ }
    try {
      const todas = (await s.conSesion()) ? await obtener("/api/agent/proposals", { slug: s.idAbierto }) : [];
      s.propuestasPendientes = filtrarPropuestasPendientes(todas).length;
    } catch {
      s.propuestasPendientes = 0;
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
    if (!area) return notify(t("csp.open_uxyn_first"), "mal");
    area.value = texto;
    area.dispatchEvent(new Event("input"));
    const enviarBtn = [...s.zonaAgente.querySelectorAll("button")].find((b) => (b.textContent || "").trim() === t("cai.send"));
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
    s.pasoActual = id;
    if (id === "proposito" && desdeArchivo) s.editorVisibleEnProposito = true;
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
      titulo = t("csp.now_working");
      detalle = t("csp.now_working_text");
    } else if (s.propuestasPendientes > 0) {
      tono = "revisar";
      titulo = s.propuestasPendientes === 1 ? t("csp.now_pending_one") : t("csp.now_pending", { count: s.propuestasPendientes });
      detalle = t("csp.now_pending_text");
      acciones.push(button(t("cs.cta.revisar_one"), s.irAPorRevisar, { class: "primario", icono: "check" }));
    } else if (recomendado === "entregar") {
      tono = "listo";
      titulo = pasos.entregar.hecho ? t("csp.now_in_use") : t("csp.now_ready");
      detalle = pasos.entregar.hecho
        ? t("csp.now_in_use_text")
        : t("csp.now_ready_text");
      if (s.pasoActual !== "entregar") acciones.push(button(t("csp.go_deliver"), () => s.elegirPaso("entregar"), { class: "primario", icono: "flecha" }));
    } else {
      const paso = PASO[recomendado];
      const e = pasos[recomendado];
      const primero = [...e.archivos.entries()][0];
      titulo = `${t("csw.step_word")} ${PASOS.indexOf(paso) + 1} \u00B7 ${paso.titulo}`;
      detalle = recomendado === "probar"
        ? (e.problemas[0]?.texto || t("csp.now_test_text"))
        : (primero ? primero[1].texto : paso.lema);
      if (s.pasoActual !== recomendado) {
        acciones.push(button(`${t("csp.go_to")} ${paso.titulo}`, () => s.elegirPaso(recomendado), { class: "primario", icono: "flecha" }));
      } else if (primero && recomendado !== "probar") {
        // The guide below already offers "Let uxyn complete this step": here, jump straight to the first gap.
        acciones.push(button(t("csp.go_first_gap"), () => s.abierto?.abrirArchivo(primero[0], primero[1].linea ? { linea: primero[1].linea } : undefined)
          .catch((x) => notify(x.message || String(x), "mal")), { class: "primario", icono: "editar" }));
      } else if (recomendado === "probar") {
        acciones.push(button(t("al.open_systems") === "Abrir en Sistemas" ? t("csp.open_sim") : t("csp.open_sim"), s.abrirSimulador, { class: "primario", icono: "chat" }));
      }
    }
    vaciar(s.zonaAhora,
      h("div", { class: `ahora${tono ? ` ahora-${tono}` : ""}` },
        h("div", { class: "ahora-texto" },
          h("span", { class: "ahora-etiqueta", text: t("csp.now_label") }),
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
      return h("p", { class: "guia-vacia tenue" }, icon("check"), ` ${t("csp.files_done")}`);
    }
    return h("ul", { class: "guia-archivos" }, rutas.map((rel) => {
      const info = e.archivos.get(rel);
      const n = info ? info.huecos || 1 : 0;
      return h("li", { class: `guia-archivo${n ? "" : " completo"}` },
        h("span", { class: "guia-archivo-marca", "aria-hidden": "true" }, n ? String(n) : icono("check")),
        h("span", { class: "guia-archivo-texto" },
          h("code", { texto: rel }),
          h("span", { class: "tenue", text: info?.texto && n ? info.texto : (ROL_ARCHIVO[rel] || t("csp.file_complete")) })),
        button(n ? t("csp.fill") : t("fe_tree.open"), () => s.abierto?.abrirArchivo(rel, info?.linea ? { linea: info.linea } : undefined)
          .catch((x) => notify(x.message || String(x), "mal")), { class: `pequeno${n ? "" : " fantasma"}` }));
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
      acciones.push(button(t("csp.let_uxyn_step"), () => s.pedirAUxyn(paso.pedido), { class: "pequeno", icono: "creador" }));
    }
    if (siguiente) acciones.push(button(`${t("csp.next_step")} ${siguiente.titulo}`, () => s.elegirPaso(siguiente.id), { class: `pequeno${e.hecho ? " primario" : ""}`, icono: "flecha" }));
    vaciar(s.zonaGuia,
      h("section", { class: "tarjeta guia-paso", "aria-label": `${t("csw.step_word")} ${idx + 1}: ${paso.titulo}` },
        h("div", { class: "guia-cabecera" },
          h("span", { class: "guia-numero", text: `${t("csp.step_of", { n: idx + 1, total: PASOS.length })}` }),
          h("h2", { texto: paso.titulo }),
          e.hecho ? insignia(textoEstadoPaso(s.pasoActual, e), "bien") : null),
        h("p", { class: "guia-texto", texto: paso.guia }),
        ...extra,
        acciones.length ? h("div", { class: "fila guia-acciones" }, acciones) : null));
  }
  s.pintarGuia = pintarGuia;

function tarjetaTrabajo(titulo, ...hijos) {
    return h("section", { class: "tarjeta trabajo-bloque" }, titulo ? h("h3", { text: titulo }) : null, ...hijos);
  }
  s.tarjetaTrabajo = tarjetaTrabajo;

function trabajoProbar() {
    const e = s.estadoPasos.pasos;
    const problemas = PASOS.flatMap((p) => s.estadoPasos.pasos[p.id].problemas);
    const huecos = ["proposito", "reglas", "piezas"].reduce((n, id) => n + e[id].huecos, 0);
    const validacion = h("div", { class: "pila" },
      !huecos && !problemas.length && e.probar.hecho
        ? h("div", { class: "banda bien" }, icon("check"), ` ${t("csp.validates")}`)
        : h("div", { class: "pila" },
          huecos ? h("p", { text: t("csp.gaps_left", { count: huecos }) }) : null,
          problemas.length ? h("ul", { class: "lista-problemas" }, problemas.map((p) => h("li", {},
            p.rel ? h("button", { type: "button", class: "enlace", text: p.rel,
              onclick: () => s.abierto?.abrirArchivo(p.rel).catch((x) => notify(x.message, "mal")) }) : null,
            p.rel ? " " : null, h("span", { text: p.rel ? p.texto.slice(p.rel.length + 1).trim() : p.texto })))) : null,
          s.estadoPasos.siguiente ? h("p", { class: "tenue", text: t("csp.next_validator", { step: s.estadoPasos.siguiente }) }) : null),
      h("div", { class: "fila" },
        button(t("csp.validate_again"), async () => {
          s.cache.cat = null;
          await s.pintarFranjas();
          s.pintarTrabajo();
          notify(t("csp.validation_updated"));
        }, { class: "pequeno", icono: "check" }),
        problemas.length || huecos ? button(t("csp.let_uxyn_fix"), () => s.pedirAUxyn(t("csp.fix_prompt", { base: PASOS[1].pedido })), { class: "pequeno", icono: "creador" }) : null));
    return [
      s.tarjetaTrabajo(t("csp.validation"), validacion),
      s.tarjetaTrabajo(t("csp.simulator"),
        h("p", { class: "tenue", text: t("csp.simulator_text") }),
        h("div", { class: "fila" },
          button(t("csp.open_sim"), s.abrirSimulador, { class: "pequeno primario", icono: "chat" }),
          button(t("csp.ask_review"), () => s.pedirAUxyn(PASO.probar.pedido), { class: "pequeno" }))),
    ];
  }
  s.trabajoProbar = trabajoProbar;
}
