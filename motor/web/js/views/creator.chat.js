import { obtener, enviar } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, vaciar, boton, avisar, insignia } from "../ui.js";
import { anotar } from "../log.js";
import { cajaAgente } from "./creator-home.js";
import { pedidoParaUxyn } from "./text-annotations.js";
import { PEDIDO_COMPLETAR, ayudaSinIA, capacidadesAgente, mensajeAgente, nuevoIdProgreso, trabajando } from "./agent-chat.js";
import { selectorIA } from "./creator.ai.js";
import { conflicto, sincronizarBorrador, tarjetaCreador } from "./creator.sync.js";

export async function chatAgente(contexto, {
  conversacionInicial = null,
  slugInicial = null,
  sugerencias = null,
  alEmpezarTurno = null,
  alTerminarTurno = null,
  alProponer = null,
} = {}) {
  const { sel, elegido } = await selectorIA();
  // Historial del chat simple (sin agente): uno por modo, para no mezclar el simulador con el asistente.
  const historiales = { asistente: [], simulador: [] };
  let conversacion = conversacionInicial;
  let modo = "asistente";
  let adjuntos = null;
  const saludoAsistente = "Hola, soy uxyn. Dime qué quieres cambiar o elige una sugerencia de abajo. Lo que proponga queda en «Por revisar» hasta que lo aceptes.";
  const saludoSimulador = "Ahora soy el agente que sigue este sistema. Pídeme algo que debería rechazar y comprueba que lo cumplo.";
  const hilo = h("div", { class: "pila conversacion", role: "log", "aria-live": "polite" },
    h("div", { class: "mensaje ia", texto: saludoAsistente }));
  const propuestaLocal = h("div", { class: "pila" });
  const pregunta = h("textarea", { "aria-label": "Mensaje para uxyn", rows: 3, class: "breve", placeholder: "Escribe aquí (Ctrl+Enter para enviar)" });
  const conAgente = () => modo === "asistente" && elegido().proveedor === "agente";
  const enSimulador = () => modo === "simulador";
  const abierto = () => {
    const c = contexto();
    if (!c) throw new Error("Abre o crea un sistema para que uxyn pueda trabajar con él.");
    return c;
  };
  const slugDe = () => slugInicial || contexto()?.id || null;
  const refrescarSugerencias = async () => (sugerencias ? sugerencias.refrescar() : []);
  const decir = (quien, texto, ...extra) => {
    const quienIa = enSimulador() ? "Simulador" : (conAgente() ? "uxyn" : "IA");
    hilo.append(quien === "ia"
      ? mensajeAgente(texto, { extra, quien: quienIa })
      : h("div", { class: `mensaje ${quien}` }, h("div", { texto }), ...extra));
    hilo.scrollTop = hilo.scrollHeight;
  };
  /** «Revisar y aceptar» de una tarjeta de cambios: lleva a «Por revisar», donde se aceptan o corrigen. */
  function irARevisar() {
    const destino = sugerencias?.nodo;
    if (!destino) return;
    destino.scrollIntoView({ behavior: "smooth", block: "start" });
    destino.querySelector("button, [tabindex]")?.focus({ preventScroll: true });
  }
  function pintarSaludo() {
    const primero = hilo.querySelector(".mensaje.ia");
    if (primero && hilo.children.length === 1) primero.textContent = enSimulador() ? saludoSimulador : saludoAsistente;
  }
  async function turnoAgente(texto) {
    const c = contexto();
    const archivos = adjuntos.adjuntos();
    decir("tuyo", texto, archivos.length ? h("div", { class: "tenue", texto: `Adjuntó: ${archivos.map((a) => a.nombre).slice(0, 5).join(", ")}${archivos.length > 5 ? "…" : ""}` }) : null);
    adjuntos.vaciar();
    await pedirTurno({ mensaje: texto, id: c?.id || null, adjuntos: archivos });
  }
  async function pedirTurno(cuerpo) {
    const c = contexto();
    if (alEmpezarTurno) await alEmpezarTurno();
    anotar({
      nivel: "info", origen: "agente", titulo: "Turno uxyn",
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
      anotar({ nivel: "error", origen: "agente", titulo: "Turno uxyn falló", detalle: e.message || String(e) });
      if (alTerminarTurno) await alTerminarTurno();
      const fallo = mensajeAgente(e.message || String(e), {
        error: true,
        extra: [ayudaSinIA(e.message, e.codigo), e.codigo === "uxyn_sin_ia" ? null : h("div", { class: "fila" }, boton("Reintentar", async () => { fallo.remove(); await pedirTurno(cuerpo); }, { clase: "pequeno", icono: "deshacer" }))],
      });
      hilo.append(fallo);
      hilo.scrollTop = hilo.scrollHeight;
      return;
    }
    espera.parar();
    if (r.conflicto) {
      anotar({ nivel: "aviso", origen: "creador", titulo: "Conflicto web ↔ equipo", datos: { slug: r.slug } });
      if (alTerminarTurno) await alTerminarTurno();
      decir("ia", "Tu sistema cambió en la web y en este equipo. Elige qué versión conservar y vuelve a enviar el mensaje.");
      vaciar(propuestaLocal, conflicto(r, (cual) => sincronizarBorrador("subir", r.slug, propuestaLocal, null, cual)));
      return;
    }
    conversacion = r.conversacion;
    anotar({
      nivel: "info", origen: "agente", titulo: "Turno uxyn terminó",
      datos: { conversacion, propuestas: r.propuestas, borrador: r.borrador, traido: r.traido, acciones: (r.acciones || []).length },
    });
    hilo.append(mensajeAgente(r.respuesta, { acciones: r.acciones, alRevisar: irARevisar }));
    hilo.scrollTop = hilo.scrollHeight;
    if (typeof refrescarLista === "function") void refrescarLista();
    if (r.propuestas?.length) {
      const pendientes = await refrescarSugerencias();
      if (pendientes?.length) {
        anotar({ nivel: "aviso", origen: "creador", titulo: `${pendientes.length} sugerencia(s) en Por revisar` });
        decir("ia", `Hay ${pendientes.length === 1 ? "1 sugerencia" : `${pendientes.length} sugerencias`} en «Por revisar» (arriba). Acéptala o corrígela ahí.`);
      }
      if (alProponer) await alProponer(pendientes);
    } else {
      await refrescarSugerencias();
    }
    if (alTerminarTurno) await alTerminarTurno();
  }
  /** Si el error es «no hay IA», lo explica en el hilo con opciones concretas (y no solo un aviso fugaz). */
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
      await turnoAgente(`Mejora el archivo ${c.rutaActual()}${pregunta.value.trim() ? `: ${pregunta.value.trim()}` : " (claridad, precisión y lo que falte)"}.`);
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
    vaciar(propuestaLocal, h("div", { class: "fila separada" }, h("b", { texto: `Propuesta para ${r.rel}` }), insignia(r.modelo)),
      vistaDiferencias(c.textarea.value, r.propuesta),
      h("div", { class: "fila" },
        boton("Aceptar", () => { c.textarea.value = r.propuesta; c.textarea.dispatchEvent(new Event("input")); vaciar(propuestaLocal); avisar("En el editor: revisa y pulsa «Guardar archivo»"); }, { clase: "pequeno primario" }),
        boton("Descartar", () => vaciar(propuestaLocal), { clase: "pequeno" })));
  }
  async function revisar() {
    const c = abierto();
    if (conAgente()) return turnoAgente("Revisa el sistema completo y dime, en lenguaje sencillo, qué le falta o qué mejorarías.");
    try {
      const r = await enviar("/api/creator/review", { id: c.id, ...elegido() });
      decir("ia", r.texto);
    } catch (e) {
      if (!explicarSiFaltaIA(e)) throw e;
    }
  }
  /** «Completar el sistema»: el mismo pedido que la web (núcleo y después todo el esqueleto, como sugerencia). */
  async function completar() {
    abierto();
    if (!conAgente()) {
      avisar("«Completar el sistema» lo hace uxyn: elige «uxyn (tu cuenta)» en «Qué IA usar».", "mal");
      return;
    }
    await turnoAgente(PEDIDO_COMPLETAR);
  }
  async function hablar() {
    const texto = pregunta.value.trim();
    if (!texto) return;
    if (!contexto()) {
      avisar("Abre o crea un sistema para hablar con uxyn.", "mal");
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
      // «uxyn (tu cuenta)» no es un proveedor de chat: el simulador (y el chat simple) usan la IA de la cuenta.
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
      vaciar(hilo);
      for (const m of previa.mensajes || []) {
        if (m.rol === "user") decir("tuyo", textoMostrado(m.texto));
        else hilo.append(mensajeAgente(m.texto, { acciones: m.acciones, fecha: m.fecha }));
      }
      hilo.scrollTop = hilo.scrollHeight;
    } catch { /* sin la conversación anterior: se empieza una nueva */ }
  }
  await refrescarSugerencias();
  const btnAsistente = h("button", { type: "button", class: "segmento", "aria-pressed": "true" }, "uxyn");
  const btnSimulador = h("button", { type: "button", class: "segmento", "aria-pressed": "false", title: "Prueba el sistema como lo seguiría un agente de IA" }, "Simulador");
  // «Usar mis notas»: las notas y los resaltados de la revisión de archivos guían a uxyn.
  const botonNotas = boton("Usar mis notas", () => usarNotas(), { clase: "chip-sugerencia", titulo: "uxyn mejora el sistema guiándose por tus notas y resaltados abiertos" });
  const chipNotas = h("li", { hidden: true }, botonNotas);
  async function leerNotas() {
    const id = slugDe();
    if (!id) return [];
    try { return await obtener("/api/annotations", { id }); } catch { return []; }
  }
  async function refrescarNotas() {
    const abiertas = (await leerNotas()).filter((a) => a.estado === "abierta").length;
    chipNotas.hidden = !abiertas;
    botonNotas.lastChild.textContent = `Usar mis notas (${abiertas})`;
  }
  async function usarNotas() {
    const texto = pedidoParaUxyn(await leerNotas());
    if (!texto) { avisar("No tienes notas ni resaltados abiertos. Déjalos en «Revisar archivos» de Mis sistemas.", "mal"); return; }
    if (conAgente()) return turnoAgente(texto);
    pregunta.value = texto;
    return hablar();
  }
  const sugerir = (texto, accion, titulo) => {
    const b = boton(texto, accion, { clase: "chip-sugerencia", titulo });
    return h("li", {}, b);
  };
  const atajos = h("div", { class: "chat-sugerencias" },
    h("span", { class: "chat-sugerencias-titulo", texto: "Sugerencias" }),
    h("ul", { class: "chat-sugerencias-lista" },
      sugerir("Completar el sistema", completar, "uxyn rellena el núcleo y todo el esqueleto y lo deja en «Por revisar»"),
      sugerir("Revisar el sistema", revisar, "uxyn te dice qué le falta o qué mejoraría"),
      sugerir("Mejorar el archivo abierto", mejorar, "Si escribes algo abajo, uxyn lo usa como instrucción"),
      chipNotas));
  const enviarBoton = boton("Enviar", hablar, { clase: "pequeno primario" });
  const selConversacion = h("select", { "aria-label": "Conversación guardada", class: "chat-historial", hidden: true });
  const empezarDeNuevo = () => {
    conversacion = null;
    historiales[modo] = [];
    selConversacion.value = "";
    vaciar(hilo, h("div", { class: "mensaje ia", texto: enSimulador() ? saludoSimulador : saludoAsistente }));
  };
  const btnNueva = boton("", empezarDeNuevo, { clase: "pequeno fantasma solo-icono", icono: "mas", titulo: "Conversación nueva" });
  btnNueva.setAttribute("aria-label", "Conversación nueva");
  const barraHistorial = h("div", { class: "chat-historial-barra" }, selConversacion, btnNueva);
  async function cargarHistorial(id) {
    const previa = await obtener("/api/agent/conversation", { id });
    conversacion = previa.id || id;
    vaciar(hilo);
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
    } catch { /* sin listado */ }
    // Como en la web: sin conversación pedida, se reanuda la más reciente de este sistema.
    if (!reanudada && !conversacion && slug && lista.length && hilo.children.length <= 1) {
      reanudada = true;
      try { await cargarHistorial(lista[0].id); } catch { /* se empieza una nueva */ }
    }
    reanudada = true;
    selConversacion.hidden = !lista.length && !conversacion;
    vaciar(selConversacion, h("option", { value: "", texto: "Conversación nueva" }));
    for (const c of lista) {
      selConversacion.append(h("option", {
        value: String(c.id),
        texto: `${c.titulo || ("#" + c.id)}${c.actualizada ? " · " + new Date(c.actualizada).toLocaleString(getLocale(), { dateStyle: "short", timeStyle: "short" }) : ""}`,
        selected: conversacion === c.id,
      }));
    }
    if (conversacion && ![...selConversacion.options].some((o) => o.value === String(conversacion))) {
      selConversacion.append(h("option", { value: String(conversacion), texto: `Conversación #${conversacion}`, selected: true }));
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
      avisar(e.message || String(e), "mal");
    }
  });
  function aplicarModo(nuevo) {
    modo = nuevo;
    btnAsistente.setAttribute("aria-pressed", String(modo === "asistente"));
    btnSimulador.setAttribute("aria-pressed", String(modo === "simulador"));
    atajos.hidden = modo === "simulador";
    barraHistorial.hidden = modo === "simulador";
    pregunta.setAttribute("aria-label", modo === "simulador" ? "Mensaje para el simulador" : "Mensaje para uxyn");
    enviarBoton.textContent = "Enviar";
    pintarSaludo();
  }
  btnAsistente.addEventListener("click", () => aplicarModo("asistente"));
  btnSimulador.addEventListener("click", () => aplicarModo("simulador"));
  adjuntos = cajaAgente({ etiqueta: "Mensaje", textarea: pregunta });
  void refrescarNotas();
  adjuntos.ponerAccion(enviarBoton);
  void refrescarLista();
  // Contrato uxyn 2: qué sabe hacer y si hay una IA con la que trabajar (sin clave en la cuenta ni plataforma).
  const avisoIA = h("div", { class: "aviso-sin-ia", hidden: true });
  const capacidades = h("div", {});
  let sinIA = false;
  const pintarAvisoIA = () => { avisoIA.hidden = !(sinIA && conAgente() && !enSimulador()); };
  sel.addEventListener("change", pintarAvisoIA);
  btnAsistente.addEventListener("click", pintarAvisoIA);
  btnSimulador.addEventListener("click", pintarAvisoIA);
  void obtener("/api/agent/info").then((info) => {
    vaciar(capacidades, capacidadesAgente(info));
    if (info?.ia && info.ia.disponible === false) {
      sinIA = true;
      vaciar(avisoIA, ayudaSinIA("", "uxyn_sin_ia"));
      pintarAvisoIA();
    }
  }).catch(() => { /* sin información: el chat funciona igual y los errores lo explican */ });
  // Arriba solo el modo y el historial; el hilo ocupa el espacio; debajo, sugerencias, la caja y la IA elegida.
  const raiz = h("div", { class: "chat-agente" },
    h("div", { class: "chat-barra" },
      h("div", { class: "segmentado modos-chat", role: "group", "aria-label": "Modo del chat" }, btnAsistente, btnSimulador),
      barraHistorial),
    hilo,
    avisoIA,
    propuestaLocal,
    atajos,
    adjuntos.nodo,
    h("div", { class: "chat-pie" },
      h("label", { class: "ia-selector" }, h("span", { texto: "IA" }), sel),
      capacidades));
  // El Taller guiado abre el simulador desde el paso «Probar» y vuelve a uxyn al pedirle un paso.
  raiz.ponerModo = (m) => { aplicarModo(m === "simulador" ? "simulador" : "asistente"); pintarAvisoIA(); };
  raiz.usarNotas = usarNotas;
  return raiz;
}
