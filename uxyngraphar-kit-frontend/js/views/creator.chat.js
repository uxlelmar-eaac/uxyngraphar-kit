// Workshop chat: talks to uxyn (local agent) or to a plain chat AI; also a system simulator for testing.

import { obtener, enviar } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, clear, button, notify, badge } from "../ui.js";
import { record } from "../log.js";
import { cajaAgente } from "./creator-home.js"; // creator-home.js: migrated in a later batch
import { pedidoParaUxyn } from "./text-annotations.js";
import { PEDIDO_COMPLETAR, ayudaSinIA, capacidadesAgente, mensajeAgente, nuevoIdProgreso, trabajando } from "./agent-chat.js";
import { selectorIA, textoMostrado, vistaDiferencias } from "./creator.ai.js";
import { conflicto, sincronizarBorrador, tarjetaCreador } from "./creator.sync.js";
import { t } from "../i18n/index.js";

// `chatAgente`: legacy Spanish name still imported by unmigrated views.
export async function chatAgente(contexto, {
  conversacionInicial = null,
  slugInicial = null,
  sugerencias = null,
  alEmpezarTurno = null,
  alTerminarTurno = null,
  alProponer = null,
} = {}) {
  const { sel, elegido } = await selectorIA();
  // History of the plain chat (no agent): one per mode, so the simulator and the assistant do not mix.
  const historiales = { asistente: [], simulador: [] };
  let conversacion = conversacionInicial;
  let modo = "asistente";
  let adjuntos = null;
  const greeting = () => (enSimulador() ? t("cai.greeting_sim") : t("cai.greeting"));
  const hilo = h("div", { class: "pila conversacion", role: "log", "aria-live": "polite" },
    h("div", { class: "mensaje ia", text: t("cai.greeting") }));
  const propuestaLocal = h("div", { class: "pila" });
  const pregunta = h("textarea", { "aria-label": t("cai.message_aria"), rows: 3, class: "breve", placeholder: t("cai.message_placeholder") });
  const conAgente = () => modo === "asistente" && elegido().proveedor === "agente";
  const enSimulador = () => modo === "simulador";
  const abierto = () => {
    const c = contexto();
    if (!c) throw new Error(t("cai.need_system"));
    return c;
  };
  const slugDe = () => slugInicial || contexto()?.id || null;
  const refrescarSugerencias = async () => (sugerencias ? sugerencias.refrescar() : []);
  const decir = (quien, texto, ...extra) => {
    const quienIa = enSimulador() ? t("cai.who_sim") : (conAgente() ? "uxyn" : "IA");
    hilo.append(quien === "ia"
      ? mensajeAgente(texto, { extra, quien: quienIa })
      : h("div", { class: `mensaje ${quien}` }, h("div", { text: texto }), ...extra));
    hilo.scrollTop = hilo.scrollHeight;
  };
  /** "Review and accept" of a change card: takes you to "To review", where they are accepted or fixed. */
  function irARevisar() {
    const destino = sugerencias?.nodo;
    if (!destino) return;
    destino.scrollIntoView({ behavior: "smooth", block: "start" });
    destino.querySelector("button, [tabindex]")?.focus({ preventScroll: true });
  }
  function pintarSaludo() {
    const primero = hilo.querySelector(".mensaje.ia");
    if (primero && hilo.children.length === 1) primero.textContent = greeting();
  }
  async function turnoAgente(texto) {
    const c = contexto();
    const archivos = adjuntos.adjuntos();
    decir("tuyo", texto, archivos.length ? h("div", { class: "tenue", text: t("cai.attached", { list: archivos.map((a) => a.nombre).slice(0, 5).join(", ") }) + (archivos.length > 5 ? "..." : "") }) : null);
    adjuntos.vaciar();
    await pedirTurno({ mensaje: texto, id: c?.id || null, adjuntos: archivos });
  }
  async function pedirTurno(cuerpo) {
    const c = contexto();
    if (alEmpezarTurno) await alEmpezarTurno();
    record({
      nivel: "info", origen: "agente", titulo: t("cai.log.turn"),
      datos: { id: c?.id || cuerpo.id, conversacion, chars: String(cuerpo.mensaje || "").length },
    });
    const progreso = nuevoIdProgreso();
    const espera = trabajando();
    hilo.append(espera.nodo);
    hilo.scrollTop = hilo.scrollHeight;
    espera.seguir(progreso);
    let r;
    try {
      r = await enviar("/api/agent/turn", { ...cuerpo, conversacion, progreso });
    } catch (e) {
      espera.parar();
      record({ nivel: "error", origen: "agente", titulo: t("cai.log.turn_failed"), detalle: e.message || String(e) });
      if (alTerminarTurno) await alTerminarTurno();
      const fallo = mensajeAgente(e.message || String(e), {
        error: true,
        extra: [ayudaSinIA(e.message, e.codigo), e.codigo === "uxyn_sin_ia" ? null : h("div", { class: "fila" }, button(t("common.retry"), async () => { fallo.remove(); await pedirTurno(cuerpo); }, { class: "pequeno", icono: "deshacer" }))],
      });
      hilo.append(fallo);
      hilo.scrollTop = hilo.scrollHeight;
      return;
    }
    espera.parar();
    if (r.conflicto) {
      record({ nivel: "aviso", origen: "creador", titulo: t("cai.log.conflict"), datos: { slug: r.slug } });
      if (alTerminarTurno) await alTerminarTurno();
      decir("ia", t("cai.conflict_msg"));
      clear(propuestaLocal, conflicto(r, (cual) => sincronizarBorrador("subir", r.slug, propuestaLocal, null, cual)));
      return;
    }
    conversacion = r.conversacion;
    record({
      nivel: "info", origen: "agente", titulo: t("cai.log.turn_done"),
      datos: { conversacion, propuestas: r.propuestas, borrador: r.borrador, traido: r.traido, acciones: (r.acciones || []).length },
    });
    hilo.append(mensajeAgente(r.respuesta, { acciones: r.acciones, alRevisar: irARevisar }));
    hilo.scrollTop = hilo.scrollHeight;
    if (typeof refrescarLista === "function") void refrescarLista();
    if (r.propuestas?.length) {
      const pendientes = await refrescarSugerencias();
      if (pendientes?.length) {
        record({ nivel: "aviso", origen: "creador", titulo: t("cai.log.pending", { count: pendientes.length }) });
        decir("ia", t("cai.pending_msg", { count: pendientes.length }));
      }
      if (alProponer) await alProponer(pendientes);
    } else {
      await refrescarSugerencias();
    }
    if (alTerminarTurno) await alTerminarTurno();
  }
  /** If the error is "no AI", it explains it in the thread with concrete options (not just a fading notice). */
  function explicarSiFaltaIA(e) {
    const ayuda = ayudaSinIA(e?.message, e?.codigo);
    if (!ayuda) return false;
    hilo.append(mensajeAgente(e.message, { error: true, extra: [ayuda] }));
    hilo.scrollTop = hilo.scrollHeight;
    return true;
  }
  async function mejorar() {
    const c = abierto();
    if (conAgente()) {
      await turnoAgente(`${t("cai.improve_prompt", { file: c.rutaActual() })}${pregunta.value.trim() ? `: ${pregunta.value.trim()}` : t("cai.improve_default")}.`);
      pregunta.value = "";
      return;
    }
    let r;
    try {
      r = await enviar("/api/creator/improve", { id: c.id, rel: c.rutaActual(), contenido: c.textarea.value, instruccion: pregunta.value.trim(), ...elegido() });
    } catch (e) {
      if (explicarSiFaltaIA(e)) return;
      throw e;
    }
    pregunta.value = "";
    clear(propuestaLocal, h("div", { class: "fila separada" }, h("b", { text: t("cai.proposal_for", { rel: r.rel }) }), badge(r.modelo)),
      vistaDiferencias(c.textarea.value, r.propuesta),
      h("div", { class: "fila" },
        button(t("flows.apply.confirm"), () => { c.textarea.value = r.propuesta; c.textarea.dispatchEvent(new Event("input")); clear(propuestaLocal); notify(t("cai.accepted")); }, { class: "pequeno primario" }),
        button(t("flows.apply.none"), () => clear(propuestaLocal), { class: "pequeno" })));
  }
  async function revisar() {
    const c = abierto();
    if (conAgente()) return turnoAgente(t("cai.review_prompt"));
    try {
      const r = await enviar("/api/creator/review", { id: c.id, ...elegido() });
      decir("ia", r.texto);
    } catch (e) {
      if (!explicarSiFaltaIA(e)) throw e;
    }
  }
  /** "Complete the system": the same request as the web (core first, then the whole skeleton, as suggestions). */
  async function completar() {
    abierto();
    if (!conAgente()) {
      notify(t("cai.complete_needs_agent"), "mal");
      return;
    }
    await turnoAgente(PEDIDO_COMPLETAR);
  }
  async function hablar() {
    const texto = pregunta.value.trim();
    if (!texto) return;
    if (!contexto()) {
      notify(t("cai.need_system_talk"), "mal");
      return;
    }
    if (conAgente() && !enSimulador()) {
      pregunta.value = "";
      return turnoAgente(texto);
    }
    const c = abierto();
    const mensajes = historiales[modo];
    mensajes.push({ role: "user", content: texto });
    decir("tuyo", texto);
    pregunta.value = "";
    try {
      // "uxyn (your account)" is not a chat provider: the simulator (and the plain chat) use the account AI.
      const datos = elegido().proveedor === "agente" ? { proveedor: "servidor", modelo: "" } : elegido();
      const r = await enviar("/api/creator/chat", { id: c.id, mensajes, simulador: enSimulador(), ...datos });
      mensajes.push({ role: "assistant", content: r.texto });
      decir("ia", r.texto);
    } catch (e) {
      mensajes.pop();
      pregunta.value = pregunta.value || texto;
      if (!explicarSiFaltaIA(e)) throw e;
    }
  }
  if (conversacionInicial) {
    try {
      const previa = await obtener("/api/agent/conversation", { id: conversacionInicial });
      clear(hilo);
      for (const m of previa.mensajes || []) {
        if (m.rol === "user") decir("tuyo", textoMostrado(m.texto));
        else hilo.append(mensajeAgente(m.texto, { acciones: m.acciones, fecha: m.fecha }));
      }
      hilo.scrollTop = hilo.scrollHeight;
    } catch { /* previous conversation unavailable: a new one starts */ }
  }
  await refrescarSugerencias();
  const btnAsistente = h("button", { type: "button", class: "segmento", "aria-pressed": "true" }, "uxyn");
  const btnSimulador = h("button", { type: "button", class: "segmento", "aria-pressed": "false", title: t("cai.sim_tip") }, t("cai.sim"));
  // "Use my notes": the file-review notes and highlights guide uxyn.
  const botonNotas = button(t("cai.use_notes"), () => usarNotas(), { class: "chip-sugerencia", titulo: t("cai.use_notes_tip") });
  const chipNotas = h("li", { hidden: true }, botonNotas);
  async function leerNotas() {
    const id = slugDe();
    if (!id) return [];
    try { return await obtener("/api/annotations", { id }); } catch { return []; }
  }
  async function refrescarNotas() {
    const abiertas = (await leerNotas()).filter((a) => a.estado === "abierta").length;
    chipNotas.hidden = !abiertas;
    botonNotas.lastChild.textContent = `${t("cai.use_notes")} (${abiertas})`;
  }
  async function usarNotas() {
    const texto = pedidoParaUxyn(await leerNotas());
    if (!texto) { notify(t("cai.no_notes"), "mal"); return; }
    if (conAgente()) return turnoAgente(texto);
    pregunta.value = texto;
    return hablar();
  }
  const sugerir = (texto, accion, titulo) => {
    const b = button(texto, accion, { class: "chip-sugerencia", titulo });
    return h("li", {}, b);
  };
  const atajos = h("div", { class: "chat-sugerencias" },
    h("span", { class: "chat-sugerencias-titulo", text: t("cai.suggestions") }),
    h("ul", { class: "chat-sugerencias-lista" },
      sugerir(t("cai.sug_complete"), completar, t("cai.sug_complete_tip")),
      sugerir(t("cai.sug_review"), revisar, t("cai.sug_review_tip")),
      sugerir(t("cai.sug_improve"), mejorar, t("cai.sug_improve_tip")),
      chipNotas));
  const enviarBoton = button(t("cai.send"), hablar, { class: "pequeno primario" });
  const selConversacion = h("select", { "aria-label": t("cai.history_aria"), class: "chat-historial", hidden: true });
  const empezarDeNuevo = () => {
    conversacion = null;
    historiales[modo] = [];
    selConversacion.value = "";
    clear(hilo, h("div", { class: "mensaje ia", text: greeting() }));
  };
  const btnNueva = button("", empezarDeNuevo, { class: "pequeno fantasma solo-icono", icono: "mas", titulo: t("cai.new_conversation") });
  btnNueva.setAttribute("aria-label", t("cai.new_conversation"));
  const barraHistorial = h("div", { class: "chat-historial-barra" }, selConversacion, btnNueva);
  async function cargarHistorial(id) {
    const previa = await obtener("/api/agent/conversation", { id });
    conversacion = previa.id || id;
    clear(hilo);
    for (const m of previa.mensajes || []) {
      if (m.rol === "user") decir("tuyo", textoMostrado(m.texto));
      else hilo.append(mensajeAgente(m.texto, { acciones: m.acciones, fecha: m.fecha }));
    }
    hilo.scrollTop = hilo.scrollHeight;
    await refrescarSugerencias();
  }
  let reanudada = Boolean(conversacionInicial);
  async function refrescarLista() {
    const slug = slugDe();
    let lista = [];
    try {
      lista = await obtener("/api/agent/conversations", slug ? { slug } : {});
    } catch { /* no listing */ }
    // Like the web: with no requested conversation, resume the most recent one of this system.
    if (!reanudada && !conversacion && slug && lista.length && hilo.children.length <= 1) {
      reanudada = true;
      try { await cargarHistorial(lista[0].id); } catch { /* a new one starts */ }
    }
    reanudada = true;
    selConversacion.hidden = !lista.length && !conversacion;
    clear(selConversacion, h("option", { value: "", text: t("cai.new_conversation") }));
    for (const c of lista) {
      selConversacion.append(h("option", {
        value: String(c.id),
        text: `${c.titulo || ("#" + c.id)}${c.actualizada ? " \u00B7 " + new Date(c.actualizada).toLocaleString(getLocale(), { dateStyle: "short", timeStyle: "short" }) : ""}`,
        selected: conversacion === c.id,
      }));
    }
    if (conversacion && ![...selConversacion.options].some((o) => o.value === String(conversacion))) {
      selConversacion.append(h("option", { value: String(conversacion), text: t("cai.conversation_n", { id: conversacion }), selected: true }));
    }
  }
  selConversacion.addEventListener("change", async () => {
    const id = Number(selConversacion.value);
    if (!id) {
      empezarDeNuevo();
      return;
    }
    try {
      await cargarHistorial(id);
    } catch (e) {
      notify(e.message || String(e), "mal");
    }
  });
  function aplicarModo(nuevo) {
    modo = nuevo;
    btnAsistente.setAttribute("aria-pressed", String(modo === "asistente"));
    btnSimulador.setAttribute("aria-pressed", String(modo === "simulador"));
    atajos.hidden = modo === "simulador";
    barraHistorial.hidden = modo === "simulador";
    pregunta.setAttribute("aria-label", modo === "simulador" ? t("cai.message_sim_aria") : t("cai.message_aria"));
    enviarBoton.textContent = t("cai.send");
    pintarSaludo();
  }
  btnAsistente.addEventListener("click", () => aplicarModo("asistente"));
  btnSimulador.addEventListener("click", () => aplicarModo("simulador"));
  adjuntos = cajaAgente({ etiqueta: t("cai.message_label"), textarea: pregunta });
  void refrescarNotas();
  adjuntos.ponerAccion(enviarBoton);
  void refrescarLista();
  // uxyn contract 2: what it can do and whether there is an AI to work with (no account key nor platform).
  const avisoIA = h("div", { class: "aviso-sin-ia", hidden: true });
  const capacidades = h("div", {});
  let sinIA = false;
  const pintarAvisoIA = () => { avisoIA.hidden = !(sinIA && conAgente() && !enSimulador()); };
  sel.addEventListener("change", pintarAvisoIA);
  btnAsistente.addEventListener("click", pintarAvisoIA);
  btnSimulador.addEventListener("click", pintarAvisoIA);
  void obtener("/api/agent/info").then((info) => {
    clear(capacidades, capacidadesAgente(info));
    if (info?.ia && info.ia.disponible === false) {
      sinIA = true;
      clear(avisoIA, ayudaSinIA("", "uxyn_sin_ia"));
      pintarAvisoIA();
    }
  }).catch(() => { /* no info: the chat works the same and the errors explain it */ });
  // Top: mode and history; the thread takes the space; bottom: suggestions, the box and the chosen AI.
  const raiz = h("div", { class: "chat-agente" },
    h("div", { class: "chat-barra" },
      h("div", { class: "segmentado modos-chat", role: "group", "aria-label": t("cai.mode_aria") }, btnAsistente, btnSimulador),
      barraHistorial),
    hilo,
    avisoIA,
    propuestaLocal,
    atajos,
    adjuntos.nodo,
    h("div", { class: "chat-pie" },
      h("label", { class: "ia-selector" }, h("span", { text: "IA" }), sel),
      capacidades));
  // The guided workshop opens the simulator from the "Test" step and goes back to uxyn when asking for a step.
  raiz.ponerModo = (m) => { aplicarModo(m === "simulador" ? "simulador" : "asistente"); pintarAvisoIA(); };
  raiz.usarNotas = usarNotas;
  return raiz;
}
