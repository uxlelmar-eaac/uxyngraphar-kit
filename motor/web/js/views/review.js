// Revisión de archivos integrada en Editor: árbol coloreado por capas (Núcleo, Estándar, Común, Propio),
// lector anotable (Añadir nota / Resaltar) y panel de Notas y resaltados con copia de prompt para agentes locales.

import { obtener, enviar } from "../api.js";
import { t } from "../i18n/index.js";
import { h, vaciar, boton, avisar, icono } from "../ui.js";
import { arbolDeRutas } from "./file-editor.js";
import { CAPAS, QUE_ES, capaDe, contarCapas } from "./system-structure.js";
import { tramos, ubicar, pedidoParaAgente } from "./text-annotations.js";

const ES_TEXTO = /\.(md|json|py|txt|ya?ml|toml|csv|sh)$/i;
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;

function posicionEn(doc, nodo, desplazamiento) {
  const recorrido = document.createTreeWalker(doc, NodeFilter.SHOW_TEXT);
  let total = 0;
  for (let t = recorrido.nextNode(); t; t = recorrido.nextNode()) {
    if (t === nodo) return total + desplazamiento;
    total += t.textContent.length;
  }
  const r = document.createRange();
  r.selectNodeContents(doc);
  r.setEnd(nodo, desplazamiento);
  return r.toString().length;
}

/** Monta el workspace de Revisión embebido dentro de Editor. Devuelve { nodo, parar }. */
export async function montarRevision({ sistemaId, archivo }) {
  const id = String(sistemaId || "");
  if (!id) throw new Error("Elige un sistema para revisarlo.");
  let rutas = await obtener("/api/catalog/files", { id });
  let anotaciones = await obtener("/api/annotations", { id }).catch(() => []);
  const plegadas = new Set();
  let actual = archivo && rutas.includes(archivo) ? archivo
    : (["readme.uxyn.md", "sistema.uxyn.md", "sistema.uxyn.json"].find((r) => rutas.includes(r)) || rutas[0] || null);
  let texto = "";
  let filtro = "abiertas";

  const arbol = h("ul", { class: "estructura-arbol", "aria-label": "Carpetas y archivos del sistema" });
  const cabezaDoc = h("div", { class: "revision-doc-cabeza" });
  const doc = h("div", { class: "revision-doc", "aria-label": "Contenido del archivo", tabindex: "0" });
  const lado = h("div", { class: "revision-notas-lista" });
  const pestanas = h("div", { class: "segmentado", role: "group", "aria-label": "Qué anotaciones ver" });
  const contador = h("span", { class: "insignia" });
  const menuSel = h("div", { class: "revision-menu", role: "toolbar", "aria-label": "Herramientas para el texto elegido", hidden: true });
  const panelFlotante = h("div", { class: "revision-flotante", hidden: true });

  const botonCopiar = boton("Copiar para agente", copiarPrompt, {
    clase: "primario pequeno",
    icono: "copiar",
    titulo: "Copia un prompt con tus notas y resaltados abiertos para pegarlo en tu agente local",
  });

  async function copiarPrompt() {
    const prompt = pedidoParaAgente(id, anotaciones);
    if (!prompt) { avisar("No tienes notas ni resaltados abiertos.", "mal"); return; }
    try {
      await navigator.clipboard.writeText(prompt);
      avisar("Prompt con tus notas copiado para tu agente");
    } catch {
      avisar("No se pudo acceder al portapapeles.", "mal");
    }
  }

  const titulo = (rel) => `${CAPAS[capaDe(rel)].nombre} · ${QUE_ES[rel] || rel}`;
  function leyenda() {
    const n = contarCapas(rutas);
    return h("ul", { class: "capas-leyenda", "aria-label": "Capas del sistema" },
      ...Object.entries(CAPAS).filter(([c]) => n[c]).map(([c, { nombre, que }]) =>
        h("li", { class: `capa-${c}`, title: que }, h("span", { class: "capa-punto", "aria-hidden": "true" }),
          h("span", { texto: nombre }), h("span", { class: "tenue", texto: String(n[c]) }))));
  }

  function pintarArbol() {
    const items = [];
    const total = (n) => n.archivos.length + [...n.carpetas.values()].reduce((s, c) => s + total(c), 0);
    const notasDe = (rel) => anotaciones.filter((a) => a.estado === "abierta" && (a.archivo === rel || a.archivo.startsWith(`${rel}/`))).length;
    const recorrer = (nodo, prefijo, nivel) => {
      for (const rel of [...nodo.archivos].sort((a, b) => a.localeCompare(b))) {
        const n = notasDe(rel);
        items.push(h("li", {}, h("button", {
          type: "button", class: `estructura-nodo es-archivo capa-${capaDe(rel)}${rel === actual ? " activo" : ""}`, style: `--nivel:${nivel}`,
          "aria-current": rel === actual ? "true" : null, title: titulo(rel), onclick: () => abrir(rel),
        }, h("span", { class: "estructura-flecha" }), icono("lista"), h("span", { class: "estructura-nombre", texto: rel.split("/").pop() }),
        n ? h("span", { class: "contador contador-notas", texto: String(n), title: plural(n, "anotación abierta", "anotaciones abiertas") }) : null)));
      }
      for (const nombre of [...nodo.carpetas.keys()].sort((a, b) => a.localeCompare(b))) {
        const rel = prefijo ? `${prefijo}/${nombre}` : nombre;
        const hijo = nodo.carpetas.get(nombre);
        const plegada = plegadas.has(rel);
        items.push(h("li", {}, h("button", {
          type: "button", class: `estructura-nodo es-carpeta capa-${capaDe(rel)}`, style: `--nivel:${nivel}`, "aria-expanded": String(!plegada),
          title: titulo(rel), onclick: () => { if (plegada) plegadas.delete(rel); else plegadas.add(rel); pintarArbol(); },
        }, h("span", { class: "estructura-flecha", texto: plegada ? "▸" : "▾" }), icono("carpeta"),
        h("span", { class: "estructura-nombre", texto: `${nombre}/` }), h("span", { class: "contador", texto: String(total(hijo)) }))));
        if (!plegada) recorrer(hijo, rel, nivel + 1);
      }
    };
    recorrer(arbolDeRutas(rutas), "", 0);
    vaciar(arbol, items);
  }

  async function abrir(rel) {
    actual = rel;
    cerrarMenus();
    pintarArbol();
    const capa = capaDe(rel);
    vaciar(cabezaDoc, h("span", { class: `capa-insignia capa-${capa}`, title: CAPAS[capa].que, texto: CAPAS[capa].nombre }),
      h("code", { texto: rel }), QUE_ES[rel] ? h("span", { class: "tenue", texto: QUE_ES[rel] }) : null);
    if (!ES_TEXTO.test(rel)) {
      texto = "";
      vaciar(doc, h("p", { class: "tenue", texto: "Este archivo no es de texto: cambia a Editar para verlo." }));
      return;
    }
    vaciar(doc, h("p", { class: "tenue", texto: "Cargando…" }));
    texto = String((await obtener("/api/catalog/file", { id, rel }))?.contenido ?? "");
    pintarDoc();
    doc.scrollTop = 0;
  }

  function pintarDoc() {
    const delArchivo = anotaciones.filter((a) => a.archivo === actual && a.estado === "abierta");
    vaciar(doc, texto ? tramos(texto, delArchivo).map((t) => (t.anotacion
      ? h("mark", { class: `marca marca-${t.anotacion.tipo}`, "data-anotacion": t.anotacion.id,
        title: t.anotacion.tipo === "nota" ? `Nota: ${t.anotacion.nota}` : "Resaltado",
        onclick: () => enfocarNota(t.anotacion.id) }, t.texto)
      : document.createTextNode(t.texto)))
      : h("p", { class: "tenue", texto: "Archivo vacío." }));
  }

  let eleccion = null;
  function cerrarMenus() {
    menuSel.hidden = true;
    panelFlotante.hidden = true;
    eleccion = null;
  }
  function colocar(nodo, rect) {
    const caja = pagina.getBoundingClientRect();
    nodo.style.top = `${Math.max(rect.top - caja.top - 46, 4)}px`;
    nodo.style.left = `${Math.min(Math.max(rect.left - caja.left, 4), Math.max(4, caja.width - 360))}px`;
  }
  function alSoltar() {
    const s = window.getSelection();
    if (!s || s.isCollapsed || !s.rangeCount || !texto) { if (panelFlotante.hidden) menuSel.hidden = true; return; }
    const r = s.getRangeAt(0);
    if (!doc.contains(r.startContainer) || !doc.contains(r.endContainer)) return;
    const inicio = posicionEn(doc, r.startContainer, r.startOffset);
    const fin = posicionEn(doc, r.endContainer, r.endOffset);
    const cita = texto.slice(inicio, fin);
    if (!cita.trim()) return;
    eleccion = { inicio, fin, cita };
    panelFlotante.hidden = true;
    menuSel.hidden = false;
    colocar(menuSel, r.getBoundingClientRect());
    menuSel.querySelector("button")?.focus({ preventScroll: true });
  }
  doc.addEventListener("mouseup", () => setTimeout(alSoltar, 0));
  doc.addEventListener("keyup", (e) => { if (e.shiftKey) alSoltar(); });
  const onEsc = (e) => { if (e.key === "Escape" && pagina.isConnected) cerrarMenus(); };
  document.addEventListener("keydown", onEsc);

  async function crearAnotacion(tipo, nota = "") {
    if (!eleccion) return;
    const a = await enviar("/api/annotations/create", { id, archivo: actual, tipo, cita: eleccion.cita, inicio: eleccion.inicio, fin: eleccion.fin, nota });
    anotaciones.push(a);
    window.getSelection()?.removeAllRanges();
    cerrarMenus();
    pintarTodo();
    avisar(tipo === "nota" ? "Nota guardada" : "Resaltado guardado");
  }

  function abrirFlotante(...hijos) {
    const rect = menuSel.getBoundingClientRect();
    menuSel.hidden = true;
    vaciar(panelFlotante, h("div", { class: "revision-flotante-cita", texto: `«${eleccion.cita.length > 180 ? `${eleccion.cita.slice(0, 177)}…` : eleccion.cita}»` }), ...hijos);
    panelFlotante.hidden = false;
    colocar(panelFlotante, { top: rect.top + 46, left: rect.left });
    panelFlotante.querySelector("textarea, input")?.focus();
  }

  function herramientaNota() {
    const area = h("textarea", { rows: 3, class: "breve", "aria-label": "Tu nota", placeholder: "Qué quieres que cambie o qué falta aquí…" });
    abrirFlotante(area, h("div", { class: "fila" },
      boton("Guardar nota", async () => {
        if (!area.value.trim()) { avisar("Escribe la nota primero", "mal"); return; }
        await crearAnotacion("nota", area.value);
      }, { clase: "primario pequeno" }),
      boton("Cancelar", cerrarMenus, { clase: "fantasma pequeno" })));
  }

  vaciar(menuSel,
    boton("Añadir nota", herramientaNota, { clase: "pequeno", icono: "editar", titulo: "Deja una nota sobre este fragmento" }),
    boton("Resaltar", () => crearAnotacion("resaltado"), { clase: "pequeno", icono: "etiqueta", titulo: "Marca este fragmento para revisarlo" }));

  function enfocarNota(aid) {
    const el = lado.querySelector(`[data-anotacion="${aid}"]`);
    if (!el) return;
    el.scrollIntoView({ block: "nearest", behavior: "smooth" });
    el.classList.add("destacada");
    setTimeout(() => el.classList.remove("destacada"), 1200);
  }
  async function irA(a) {
    if (a.archivo !== actual) await abrir(a.archivo);
    const marca = doc.querySelector(`[data-anotacion="${a.id}"]`);
    if (marca) {
      marca.scrollIntoView({ block: "center", behavior: "smooth" });
      marca.classList.add("destacada");
      setTimeout(() => marca.classList.remove("destacada"), 1200);
    } else avisar("Ese fragmento ya no está en el archivo (cambió después de anotarlo).", "mal");
  }
  async function cambiarEstado(a, estado) {
    Object.assign(a, await enviar("/api/annotations/update", { id, anotacion: a.id, estado }));
    pintarTodo();
  }
  async function borrarNota(a) {
    await enviar("/api/annotations/delete", { id, anotacion: a.id });
    anotaciones = anotaciones.filter((x) => x.id !== a.id);
    pintarTodo();
  }
  function pintarLado() {
    const abiertas = anotaciones.filter((a) => a.estado === "abierta");
    const lista = anotaciones.filter((a) => (filtro === "abiertas" ? a.estado === "abierta" : a.estado === "resuelta"));
    contador.textContent = plural(abiertas.length, "abierta", "abiertas");
    botonCopiar.disabled = !abiertas.length;
    vaciar(pestanas, [["abiertas", `Abiertas (${abiertas.length})`], ["resueltas", `Resueltas (${anotaciones.length - abiertas.length})`]].map(([v, t]) =>
      h("button", { type: "button", class: "segmento", "aria-pressed": String(filtro === v), onclick: () => { filtro = v; pintarLado(); } }, t)));
    if (!lista.length) {
      vaciar(lado, h("p", { class: "tenue revision-vacio", texto: filtro === "abiertas"
        ? "Selecciona texto del archivo para añadir una nota o resaltarlo. Luego cópialo como prompt para tu agente local."
        : "Aún no has resuelto ninguna." }));
      return;
    }
    vaciar(lado, lista.map((a) => {
      const perdida = a.archivo === actual && texto && !ubicar(texto, a);
      return h("article", { class: `revision-nota revision-nota-${a.tipo}`, "data-anotacion": a.id },
        h("div", { class: "fila separada" },
          h("span", { class: "revision-nota-tipo" }, icono(a.tipo === "nota" ? "editar" : "etiqueta"), a.tipo === "nota" ? "Nota" : "Resaltado"),
          h("button", { type: "button", class: "enlace revision-nota-archivo", texto: a.archivo, onclick: () => irA(a) })),
        h("button", { type: "button", class: "revision-nota-cita", onclick: () => irA(a), texto: `«${a.cita.length > 160 ? `${a.cita.slice(0, 157)}…` : a.cita}»` }),
        a.nota ? h("p", { class: "revision-nota-texto", texto: a.nota }) : null,
        perdida ? h("p", { class: "aviso-linea", texto: "El texto cambió: ya no se encuentra en el archivo." }) : null,
        h("div", { class: "fila" },
          a.estado === "abierta"
            ? boton("Resolver", () => cambiarEstado(a, "resuelta"), { clase: "pequeno", icono: "check" })
            : boton("Reabrir", () => cambiarEstado(a, "abierta"), { clase: "pequeno", icono: "deshacer" }),
          boton("Borrar", () => borrarNota(a), { clase: "fantasma pequeno", icono: "basura" })));
    }));
  }

  function pintarTodo() {
    pintarArbol();
    pintarDoc();
    pintarLado();
  }

  const pagina = h("div", { class: "revision revision-embebida" },
    h("div", { class: "revision-cuerpo" },
      h("nav", { class: "revision-arbol", "aria-label": "Archivos" }, leyenda(), arbol),
      h("section", { class: "revision-centro", "aria-label": "Archivo" }, cabezaDoc, doc,
        h("p", { class: "tenue revision-pista", texto: "Selecciona texto para Añadir nota o Resaltar." })),
      h("aside", { class: "revision-notas", "aria-label": "Notas y resaltados" },
        h("div", { class: "fila separada" }, h("h2", { texto: t("review.notes_title") }), contador),
        botonCopiar,
        pestanas, lado)),
    menuSel, panelFlotante);

  pagina.addEventListener("mousedown", (e) => {
    if (!menuSel.contains(e.target) && !panelFlotante.contains(e.target) && !doc.contains(e.target)) cerrarMenus();
  });

  pintarLado();
  if (actual) await abrir(actual);
  else vaciar(doc, h("p", { class: "tenue", texto: "Este sistema no tiene archivos." }));

  return {
    nodo: pagina,
    parar: () => document.removeEventListener("keydown", onEsc),
  };
}

/** Compatibilidad: #/revision?id=... redirige a Editor en modo Revisar. */
export async function vista(params, { ir }) {
  const id = String(params.id || "");
  if (!id) throw new Error("Falta el sistema que revisar.");
  const destino = { sistema: id, vista: "revisar" };
  if (params.archivo) destino.archivo = params.archivo;
  setTimeout(() => ir("editor", destino), 0);
  return h("p", { class: "tenue", texto: "Abriendo en Editor…" });
}
