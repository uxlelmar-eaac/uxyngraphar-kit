// Live mirror of the system in Agents: full IDE (local) or read-only view (installed, protected).

import { obtener, catalogo, nombreDe } from "../api.js";
import { h, clear, button, badge, icon } from "../ui.js";
import { explorador, arbolDeRutas } from "./file-editor.js";
import { crearEditor, lenguajeDe } from "../code-editor.js";
import { t } from "../i18n/index.js";

const CLAVE = "uxyn-agentes-contexto";
const POLL_MS = 1400;

// `leerContexto`: legacy Spanish name still imported by editor.js until its next touch-up.
export function leerContexto() {
  try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch { return {}; }
}

export function guardarContexto(ctx) {
  try { localStorage.setItem(CLAVE, JSON.stringify(ctx)); } catch { /* */ }
}

function clockFingerprint(reloj) {
  if (!reloj) return "";
  const parts = Object.entries(reloj.archivos || {}).sort((a, b) => a[0].localeCompare(b[0]))
    .map(([r, m]) => `${r}:${m}`);
  return `${reloj.raiz_mtime || 0}|${parts.join(",")}`;
}

/** Mounts the workspace (the selector is already outside). Returns { nodo, parar }. */
export async function montarWorkspace({ repo, sistemaId, modo, ir }) {
  const raiz = h("div", { class: "agentes-vivo" });
  const banda = h("div", { class: "agentes-conflicto", hidden: true });
  const cuerpo = h("div", { class: "agentes-vivo-cuerpo" });
  raiz.append(banda, cuerpo);

  let vivo = true;
  let temporizador = null;
  let ultimaFirma = "";
  let ide = null;
  let ignorarHasta = "";

  function parar() {
    vivo = false;
    if (temporizador) clearTimeout(temporizador);
    temporizador = null;
  }

  function programar(fn, ms = POLL_MS) {
    if (!vivo || !raiz.isConnected) { parar(); return; }
    temporizador = setTimeout(fn, ms);
  }

  function showConflict(message, onReload) {
    clear(banda,
      h("div", { class: "banda aviso fila separada", style: "display:flex;width:100%" },
        h("span", { text: message }),
        h("div", { class: "fila" },
          button(t("al.reload"), async () => {
            banda.hidden = true;
            await onReload();
          }, { class: "pequeno primario" }),
          button(t("al.keep_mine"), () => {
            banda.hidden = true;
            ignorarHasta = ultimaFirma;
          }, { class: "pequeno" }))));
    banda.hidden = false;
  }

  if (!sistemaId) {
    clear(cuerpo,
      h("div", { class: "agentes-vacio" },
        h("p", { class: "tenue", text: t("al.pick_first") }),
        button(t("al.go_systems"), () => ir("mis-sistemas"), { class: "pequeno" })));
    return { nodo: raiz, parar };
  }

  if (modo === "instalado") {
    if (!repo) {
      clear(cuerpo, h("p", { class: "tenue", text: t("al.missing_repo") }));
      return { nodo: raiz, parar };
    }
    const local = (await catalogo(true).catch(() => [])).find((m) => m.id === sistemaId);
    clear(cuerpo,
      h("div", { class: "fila separada agentes-protegido" },
        badge(t("al.protected"), "nota"),
        h("span", { class: "tenue", text: t("al.protected_text") }),
        local
          ? button(t("al.edit_local"), () => {
            guardarContexto({ repo: "", sistema: sistemaId });
            ir("editor", { sistema: sistemaId });
          }, { class: "pequeno primario" })
          : button(t("al.open_systems"), () => ir("mis-sistemas"), { class: "pequeno" })));
    const viewer = await mountReadOnlyViewer({
      listar: () => obtener("/api/repo/system/files", { repo, id: sistemaId }),
      abrir: (rel) => obtener("/api/repo/system/file", { repo, id: sistemaId, rel }),
      reloj: () => obtener("/api/repo/system/clock", { repo, id: sistemaId }),
    });
    cuerpo.append(viewer.nodo);
    const sondear = async () => {
      if (!vivo || !raiz.isConnected) { parar(); return; }
      try {
        const reloj = await viewer.pedirReloj();
        const firma = clockFingerprint(reloj);
        if (ultimaFirma && firma !== ultimaFirma) await viewer.recargar();
        ultimaFirma = firma;
      } catch { /* network */ }
      programar(sondear);
    };
    try {
      ultimaFirma = clockFingerprint(await viewer.pedirReloj());
    } catch { /* */ }
    programar(sondear);
    const pararTodo = () => { parar(); viewer.parar?.(); };
    return { nodo: raiz, parar: pararTodo };
  }

  // Local: full IDE (file tree on the right, next to Agents)
  ide = await explorador(sistemaId, { arbolDerecha: true });
  clear(cuerpo, ide.nodo);

  const sondearLocal = async () => {
    if (!vivo || !raiz.isConnected) { parar(); return; }
    try {
      const reloj = await obtener("/api/catalog/clock", { id: sistemaId });
      const firma = clockFingerprint(reloj);
      if (ultimaFirma && firma !== ultimaFirma && firma !== ignorarHasta) {
        if (ide.haySinGuardar?.()) {
          showConflict(t("al.conflict"), async () => {
            ignorarHasta = "";
            await ide.recargar();
            ultimaFirma = clockFingerprint(await obtener("/api/catalog/clock", { id: sistemaId }).catch(() => null));
          });
        } else {
          banda.hidden = true;
          await ide.recargar();
        }
      }
      ultimaFirma = firma;
    } catch { /* */ }
    programar(sondearLocal);
  };
  try {
    ultimaFirma = clockFingerprint(await obtener("/api/catalog/clock", { id: sistemaId }));
  } catch { /* */ }
  programar(sondearLocal);

  return { nodo: raiz, parar };
}

async function mountReadOnlyViewer({ listar, abrir, reloj }) {
  const nodo = h("div", { class: "ide agentes-ro" });
  const arbol = h("ul", { class: "ide-arbol-lista", role: "tree" });
  const doc = h("pre", { class: "agentes-ro-doc", text: t("fe_viewer.pick") });
  const editor = crearEditor({ alCambiar: () => {} });
  editor.nodo.hidden = true;
  let rutas = [];
  let actual = null;
  let vivo = true;

  async function pedirReloj() {
    return reloj();
  }

  async function cargarLista() {
    rutas = await listar();
    const raiz = arbolDeRutas(rutas);
    const items = [];
    const walk = (n, level) => {
      for (const [nombre, sub] of [...n.carpetas.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
        items.push(h("li", {}, h("div", { class: "ide-nodo-fila", style: `--nivel:${level}` },
          h("span", { class: "ide-nodo-nombre" }, icon("carpeta"), h("span", { class: "ide-nodo-texto", text: nombre })))));
        walk(sub, level + 1);
      }
      for (const rel of [...n.archivos].sort((a, b) => a.localeCompare(b))) {
        items.push(h("li", {}, h("button", {
          type: "button",
          class: `ide-nodo-nombre${rel === actual ? " activo" : ""}`,
          style: `--nivel:${level}`,
          onclick: () => openFile(rel),
        }, icon("lista"), h("span", { class: "ide-nodo-texto", text: rel.split("/").pop() }))));
      }
    };
    walk(raiz, 0);
    clear(arbol, items);
  }

  async function openFile(rel) {
    actual = rel;
    await cargarLista();
    const info = await abrir(rel);
    if (info.binario) {
      editor.nodo.hidden = true;
      doc.hidden = false;
      doc.textContent = t("al.binary", { size: info.tamano || "?" });
      return;
    }
    doc.hidden = true;
    editor.nodo.hidden = false;
    editor.fijar(info.contenido || "", lenguajeDe(rel));
    if (editor.area) editor.area.readOnly = true;
  }

  async function recargar() {
    const prev = actual;
    await cargarLista();
    if (prev && rutas.includes(prev)) await openFile(prev);
    else if (rutas[0]) await openFile(rutas.find((r) => /sistema\.uxyn\.md$|readme\.uxyn\.md$/.test(r)) || rutas[0]);
  }

  clear(nodo,
    h("section", { class: "ide-principal" }, doc, editor.nodo),
    h("aside", { class: "ide-arbol" }, h("div", { class: "ide-arbol-cabeza" }, h("b", { text: t("fe.files") })), arbol));
  nodo.classList.add("ide-arbol-derecha");

  await recargar();

  return {
    nodo,
    pedirReloj,
    recargar,
    parar: () => { vivo = false; },
  };
}

/** System options for the selector, per project. */
export async function opcionesSistemas(repo, proyectos, cat) {
  const locales = (cat || []).map((m) => ({
    valor: `local:${m.id}`,
    id: m.id,
    modo: "local",
    repo: "",
    titulo: m.titulo || m.id,
    detalle: t("al.det.local"),
  }));
  if (!repo) return locales;
  const p = (proyectos || []).find((x) => x.ruta === repo);
  const byId = new Map(locales.map((l) => [l.id, l]));
  const instalados = (p?.sistemas || []).map((id) => ({
    valor: `inst:${repo}:${id}`,
    id,
    modo: "instalado",
    repo,
    titulo: byId.get(id)?.titulo || id,
    detalle: t("al.det.inst", { repo: nombreDe(repo) }),
  }));
  return [...locales, ...instalados];
}

export function parseValorSistema(valor) {
  if (!valor) return { modo: "", id: "", repo: "" };
  if (valor.startsWith("local:")) return { modo: "local", id: valor.slice(6), repo: "" };
  if (valor.startsWith("inst:")) {
    const rest = valor.slice(5);
    const i = rest.indexOf(":");
    if (i < 0) return { modo: "", id: "", repo: "" };
    return { modo: "instalado", repo: rest.slice(0, i), id: rest.slice(i + 1) };
  }
  return { modo: "local", id: valor, repo: "" };
}
