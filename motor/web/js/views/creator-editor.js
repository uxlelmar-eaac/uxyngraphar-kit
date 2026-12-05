// Workshop editor: files + form + pieces. The outputs (zip, sync, install, publish) live in the workshop
// output bar; only version touch-ups remain here.

import { obtener, enviar, catalogo, nombreDe } from "../api.js";
import { h, clear, button, notify, dialog, tabs, confirm, askFor, badge, pickMany } from "../ui.js";
import { inicioConAgente } from "./creator-home.js";
import { buildZip, downloadBlob } from "./system-zip.js";
import { explorador } from "./file-editor.js";
import { modoImportar } from "./import-system.js";
import { crearSistema, formularioBasico } from './creator-editor.create.js';
import { t } from "../i18n/index.js";

// Piece/family ids are catalog data; only the labels translate.
export const PIEZAS = {
  proceso: "ce.piece.proceso", skills: "ce.piece.skills", componentes: "ce.piece.componentes", herramientas: "ce.piece.herramientas",
  andamiaje: "ce.piece.andamiaje", plantillas: "ce.piece.plantillas", referencia: "ce.piece.referencia", ejemplos: "ce.piece.ejemplos",
  pruebas: "ce.piece.pruebas", cambios: "ce.piece.cambios",
};
export const FAMILIAS = { proceso: "flows.family.proceso", codigo: "flows.family.codigo", arquitectura: "flows.family.arquitectura", documentacion: "flows.family.documentacion",
  seguridad: "flows.family.seguridad", producto: "flows.family.producto", plataforma: "flows.family.plataforma" };

function bytesLegibles(n) {
  if (n < 1024) return `${n} bytes`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KiB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MiB`;
}

/** Downloads the local system as a .zip (text files of the catalog). */
export async function descargarZipSistema(id) {
  const lista = await obtener("/api/catalog/files", { id });
  const files = [];
  for (const rel of lista) {
    const { contenido } = await obtener("/api/catalog/file", { id, rel });
    files.push({ path: `${id}/${rel}`, data: new TextEncoder().encode(contenido) });
  }
  if (!files.length) throw new Error(t("ce.no_files"));
  downloadBlob(buildZip(files), `${id}.zip`);
  notify(t("ce.downloaded", { id: id }));
}

/** Dialog: pick registered projects and install the system (`/api/catalog/install-into`). */
export async function instalarEnProyecto(id, titulo) {
  const lista = (await obtener("/api/projects")).filter((p) => p.existe);
  if (!lista.length) {
    notify(t("flows.apply.no_projects"), "mal");
    return null;
  }
  const opciones = lista.map((p) => ({
    valor: p.ruta,
    titulo: p.nombre,
    detalle: (p.sistemas || []).includes(id) ? t("ce.has_it") : (p.grupo || ""),
  }));
  const eleccion = pickMany(opciones);
  const repos = await dialog({
    title: t("ce.install_title", { name: titulo || id }),
    content: h("div", { class: "pila" },
      h("p", { class: "tenue", text: t("ce.install_pick") }),
      eleccion.node),
    actions: [{
      text: t("projects.folder.move_btn"),
      class: "primario",
      action: () => eleccion.values().length ? eleccion.values() : (notify(t("flows.apply.pick_one"), "mal"), false),
    }],
  });
  if (!repos) return null;
  const resultados = await enviar("/api/catalog/install-into", { ids: [id], repos });
  const zona = h("ul", { class: "lista" });
  clear(zona, resultados.map((r) => h("li", {},
    h("b", { class: "espacio", text: nombreDe(r.ruta) }),
    r.error ? h("span", { class: "insignia mal", text: r.error })
      : badge(r.instalados.length ? t("ce.installed_badge") : t("ce.already_had"), "bien"))));
  await dialog({ title: t("ce.result_title"), content: zona, cancel: t("common.close"), actions: [] });
  return resultados;
}

/** Projects where this id is installed. */
export async function proyectosConSistema(id) {
  const lista = await obtener("/api/projects").catch(() => []);
  return lista.filter((p) => p.existe && (p.sistemas || []).includes(id)).map((p) => p.nombre || nombreDe(p.ruta));
}

/** Publishes the system in the Market (immutable version). Different from "Save draft to the web". */
export async function publicarEnMercado(id, zona, { alPublicar = null } = {}) {
  const cuenta = await obtener("/api/account");
  const usuario = (cuenta.usuario || "").replace(/^@/, "");
  if (!usuario || cuenta.tipo === "ninguna") {
    notify(t("ce.sign_in_first"), "mal");
    return;
  }
  const previa = await enviar("/api/catalog/publish", { id, simular: true });
  const editor = (previa.editor || "").replace(/^@/, "");
  const distinto = editor !== usuario;
  const marca = distinto ? h("input", { type: "checkbox" }) : null;
  const destino = zona || document.createElement("div");

  async function confirmarYSubir() {
    if (distinto && !marca?.checked) {
      notify(t("ce.align_editor_first", { user: usuario }), "mal");
      return;
    }
    const r = await enviar("/api/catalog/publish", { id, simular: false, alinear_editor: !!marca?.checked });
    clear(destino);
    notify(t("ce.published", { editor: r.editor, id: r.id, version: r.version }));
    if (alPublicar) await alPublicar(r);
  }

  clear(destino,
    h("div", { class: "banda" },
      h("b", { text: t("ce.publish_title") }),
      h("p", { text: `${previa.editor || editor}/${previa.id}@${previa.version}` }),
      h("p", { class: "tenue", text: `${bytesLegibles(previa.tamano || 0)} \u00B7 sha256 ${previa.sha256 || "?"}` }),
      h("p", { text: distinto
        ? t("ce.editor_mismatch", { editor: editor, user: usuario })
        : t("ce.editor_match", { user: usuario }) }),
      distinto ? h("label", { class: "casilla" }, marca, h("span", { text: t("ce.use_as_editor", { user: usuario }) })) : null,
      h("div", { class: "fila" },
        button(t("common.cancel"), () => clear(destino), { class: "pequeno fantasma" }),
        button(t("ce.publish_btn"), confirmarYSubir, { class: "pequeno primario" }))));
}

const leerJSON = (texto) => { try { return JSON.parse(texto); } catch { return null; } };

/** Form for the basics of sistema.uxyn.json: title, what it solves, type, problems and what is left out. */

/**
 * Editor of a local catalog system. Files visible by default.
 * Returns { nodo, rutaActual, textarea, recargar, abrirPestana, panelPublicar }.
 */
export async function editorSistema(id, { alCambiar = async () => {}, pestanaInicial = "archivos", alPedirSeccion = null } = {}) {
  const piezas = h("div", { class: "piezas" });
  const basico = h("div", { class: "pila" });
  const sincronia = h("div", { class: "pila salida-panel", "aria-label": t("ce.publish_title") });
  const version = h("span", {});
  let elegirPestana = () => {};

  async function pintarPiezas() {
    const c = await obtener("/api/catalog/completeness", { id });
    const presentes = new Set(c.piezas || []);
    const recomendadas = new Set(c.faltan_recomendadas || []);
    clear(piezas, Object.entries(PIEZAS).map(([p, nameKey]) => {
      const casilla = h("input", { type: "checkbox", checked: presentes.has(p) });
      casilla.addEventListener("change", async () => {
        const accion = casilla.checked ? "agregar" : "quitar";
        const nombre = t(nameKey);
        if (accion === "quitar" && !(await confirm({ title: t("ce.piece_remove_title", { name: nombre }), text: t("ce.piece_remove_text"), yes: t("agents.remove"), danger: true }))) {
          casilla.checked = true;
          return;
        }
        try {
          const r = await enviar("/api/catalog/piece", { id, accion, pieza: p });
          notify(`${nombre}: ${accion === "agregar" ? t("ce.piece_added") : t("ce.piece_removed")}` + (r.length ? `${t("ce.piece_pending")}${r.join("; ")}` : ""), r.length ? "mal" : "");
        } catch (e) { casilla.checked = !casilla.checked; throw e; }
        await recargar();
      });
      return h("label", { class: "pieza" + (presentes.has(p) ? " activa" : "") }, casilla, h("span", { text: t(nameKey) }),
        recomendadas.has(p) ? badge(t("ce.piece_recommended"), "nota") : null);
    }));
  }
  const archivos = await explorador(id, {
    alGuardado: async (rel) => {
      if (rel === "sistema.uxyn.json") clear(basico, await formularioBasico(id, recargar));
      await alCambiar();
    },
    alCambiarArchivos: async () => { await pintarPiezas(); await alCambiar(); },
  });
  async function subirVersion(nivel) {
    const v = await enviar("/api/catalog/version", { id, nivel });
    version.textContent = v;
    notify(t("ce.version_bumped", { version: v }));
    await alCambiar();
  }
  let primera = true;
  async function recargar({ notificar = true } = {}) {
    const meta = (await catalogo(true)).find((m) => m.id === id);
    version.textContent = meta?.version || "";
    clear(basico, await formularioBasico(id, recargar));
    // The explorer already loaded when created: the first time the files need no re-read.
    await Promise.all([pintarPiezas(), primera ? null : archivos.recargar()]);
    primera = false;
    // Avoids a repaint storm when mounting the editor (list + strips in cascade).
    if (notificar) await alCambiar();
  }
  // In the guided workshop (no tabs) the sections live in steps: opening a file jumps to the step that works it.
  const mostrarSeccion = (s, rel) => (alPedirSeccion ? alPedirSeccion(s, rel) : elegirPestana(s));
  async function abrirArchivo(rel, opciones) {
    await mostrarSeccion("archivos", rel);
    if (rel) await archivos.abrirArchivo(rel, opciones);
  }
  async function abrirDiferencias(...args) {
    await mostrarSeccion("archivos", args[0]);
    archivos.abrirDiferencias(...args);
  }

  const secciones = {
    archivos: h("div", { class: "pila" }, archivos.nodo),
    basico: h("div", { class: "pila" }, basico),
    piezas: h("div", { class: "pila" }, h("p", { class: "tenue", text: t("ce.pieces_hint") }), piezas),
    version: h("div", { class: "pila" },
      h("div", { class: "fila" }, h("span", {}, t("ce.local_version"), h("b", {}, version)), h("span", { class: "espacio" }),
        button(t("ce.bump_patch"), () => subirVersion("parche"), { class: "pequeno", titulo: "+ parche" }),
        button(t("ce.bump_minor"), () => subirVersion("menor"), { class: "pequeno", titulo: "+ menor" }),
        button(t("ce.bump_major"), () => subirVersion("mayor"), { class: "pequeno", titulo: "+ mayor" })),
      h("p", { class: "tenue", text: t("ce.version_hint") })),
  };
  const ids = ["archivos", "basico", "piezas", "version"];
  const barra = tabs(
    [["archivos", t("fe.files")], ["basico", t("ce.tab.basics")], ["piezas", t("ce.tab.pieces")], ["version", t("ce.tab.version")]],
    (s) => {
      for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== s;
    },
    pestanaInicial,
  );
  elegirPestana = (s) => {
    for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== s;
    [...barra.querySelectorAll("[role=tab]")].forEach((b, i) => b.setAttribute("aria-selected", String(ids[i] === s)));
  };
  for (const [k, nodo] of Object.entries(secciones)) nodo.hidden = k !== pestanaInicial;

  await recargar({ notificar: false });
  const nodo = h("div", { class: "pila editor-taller" },
    h("div", { class: "tarjeta" }, barra, ...Object.values(secciones)));
  return {
    nodo,
    rutaActual: () => archivos.rutaActual(),
    textarea: archivos.area,
    secciones,
    version,
    subirVersion,
    recargar,
    abrirPestana: elegirPestana,
    abrirArchivo,
    abrirDiferencias,
    haySinGuardar: archivos.haySinGuardar,
    panelPublicar: sincronia,
    mostrarPublicar: () => publicarEnMercado(id, sincronia),
  };
}

/** Dialog to create a system: with the minimum (skeleton) or from a specification. Returns the created id. */
/** Dialog "Create system". Returns the created id, or { id, conversacion } if the agent created it; null if cancelled. */

export { crearSistema };
