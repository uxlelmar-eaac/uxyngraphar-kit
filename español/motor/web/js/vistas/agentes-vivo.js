// Espejo en vivo del sistema en Agentes: IDE completo (local) o lectura (instalado protegido).

import { obtener, catalogo, nombreDe } from "../api.js";
import { h, vaciar, boton, insignia, avisar, icono } from "../ui.js";
import { explorador, arbolDeRutas } from "./editor-archivos.js";
import { crearEditor, lenguajeDe } from "../editor-codigo.js";

const CLAVE = "uxyn-agentes-contexto";
const POLL_MS = 1400;

export function leerContexto() {
  try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch { return {}; }
}

export function guardarContexto(ctx) {
  try { localStorage.setItem(CLAVE, JSON.stringify(ctx)); } catch { /* */ }
}

function firmaReloj(reloj) {
  if (!reloj) return "";
  const partes = Object.entries(reloj.archivos || {}).sort((a, b) => a[0].localeCompare(b[0]))
    .map(([r, m]) => `${r}:${m}`);
  return `${reloj.raiz_mtime || 0}|${partes.join(",")}`;
}

/** Monta el workspace (selector ya está fuera). Devuelve { nodo, parar }. */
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

  function mostrarConflicto(mensaje, alRecargar) {
    vaciar(banda,
      h("div", { class: "banda aviso fila separada", style: "display:flex;width:100%" },
        h("span", { texto: mensaje }),
        h("div", { class: "fila" },
          boton("Recargar", async () => {
            banda.hidden = true;
            await alRecargar();
          }, { clase: "pequeno primario" }),
          boton("Quedarme con lo mío", () => {
            banda.hidden = true;
            ignorarHasta = ultimaFirma;
          }, { clase: "pequeno" }))));
    banda.hidden = false;
  }

  if (!sistemaId) {
    vaciar(cuerpo,
      h("div", { class: "agentes-vacio" },
        h("p", { class: "tenue", texto: "Elige un sistema arriba. Aquí verás sus archivos y los cambios del agente en vivo." }),
        boton("Ir a Sistemas", () => ir("mis-sistemas"), { clase: "pequeno" })));
    return { nodo: raiz, parar };
  }

  if (modo === "instalado") {
    if (!repo) {
      vaciar(cuerpo, h("p", { class: "tenue", texto: "Falta el proyecto del sistema instalado." }));
      return { nodo: raiz, parar };
    }
    const local = (await catalogo(true).catch(() => [])).find((m) => m.id === sistemaId);
    vaciar(cuerpo,
      h("div", { class: "fila separada agentes-protegido" },
        insignia("protegido", "nota"),
        h("span", { class: "tenue", texto: "Sistema instalado: solo lectura. El núcleo no permite editarlo aquí." }),
        local
          ? boton("Editar copia local", () => {
            guardarContexto({ repo: "", sistema: sistemaId });
            ir("conexiones", { sistema: sistemaId });
          }, { clase: "pequeno primario" })
          : boton("Abrir en Sistemas", () => ir("mis-sistemas"), { clase: "pequeno" })));
    const visor = await montarVisorSoloLectura({
      listar: () => obtener("/api/repo/sistema/archivos", { repo, id: sistemaId }),
      abrir: (rel) => obtener("/api/repo/sistema/archivo", { repo, id: sistemaId, rel }),
      reloj: () => obtener("/api/repo/sistema/reloj", { repo, id: sistemaId }),
    });
    cuerpo.append(visor.nodo);
    const sondear = async () => {
      if (!vivo || !raiz.isConnected) { parar(); return; }
      try {
        const reloj = await visor.pedirReloj();
        const firma = firmaReloj(reloj);
        if (ultimaFirma && firma !== ultimaFirma) await visor.recargar();
        ultimaFirma = firma;
      } catch { /* red */ }
      programar(sondear);
    };
    try {
      ultimaFirma = firmaReloj(await visor.pedirReloj());
    } catch { /* */ }
    programar(sondear);
    const pararTodo = () => { parar(); visor.parar?.(); };
    return { nodo: raiz, parar: pararTodo };
  }

  // Local: IDE completo (árbol de archivos a la derecha, junto a Agentes)
  ide = await explorador(sistemaId, { arbolDerecha: true });
  vaciar(cuerpo, ide.nodo);

  const sondearLocal = async () => {
    if (!vivo || !raiz.isConnected) { parar(); return; }
    try {
      const reloj = await obtener("/api/catalogo/reloj", { id: sistemaId });
      const firma = firmaReloj(reloj);
      if (ultimaFirma && firma !== ultimaFirma && firma !== ignorarHasta) {
        if (ide.haySinGuardar?.()) {
          mostrarConflicto("Cambió fuera del panel (agente u otro editor).", async () => {
            ignorarHasta = "";
            await ide.recargar();
            ultimaFirma = firmaReloj(await obtener("/api/catalogo/reloj", { id: sistemaId }).catch(() => null));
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
    ultimaFirma = firmaReloj(await obtener("/api/catalogo/reloj", { id: sistemaId }));
  } catch { /* */ }
  programar(sondearLocal);

  return { nodo: raiz, parar };
}

async function montarVisorSoloLectura({ listar, abrir, reloj }) {
  const nodo = h("div", { class: "ide agentes-ro" });
  const arbol = h("ul", { class: "ide-arbol-lista", role: "tree" });
  const doc = h("pre", { class: "agentes-ro-doc", texto: "Elige un archivo." });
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
    const recorrer = (n, nivel) => {
      for (const [nombre, sub] of [...n.carpetas.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
        items.push(h("li", {}, h("div", { class: "ide-nodo-fila", style: `--nivel:${nivel}` },
          h("span", { class: "ide-nodo-nombre" }, icono("carpeta"), h("span", { class: "ide-nodo-texto", texto: nombre })))));
        recorrer(sub, nivel + 1);
      }
      for (const rel of [...n.archivos].sort((a, b) => a.localeCompare(b))) {
        items.push(h("li", {}, h("button", {
          type: "button",
          class: `ide-nodo-nombre${rel === actual ? " activo" : ""}`,
          style: `--nivel:${nivel}`,
          onclick: () => abrirArchivo(rel),
        }, icono("lista"), h("span", { class: "ide-nodo-texto", texto: rel.split("/").pop() }))));
      }
    };
    recorrer(raiz, 0);
    vaciar(arbol, items);
  }

  async function abrirArchivo(rel) {
    actual = rel;
    await cargarLista();
    const info = await abrir(rel);
    if (info.binario) {
      editor.nodo.hidden = true;
      doc.hidden = false;
      doc.textContent = `(binario · ${info.tamano || "?"} bytes)`;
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
    if (prev && rutas.includes(prev)) await abrirArchivo(prev);
    else if (rutas[0]) await abrirArchivo(rutas.find((r) => /sistema\.uxyn\.md$|readme\.uxyn\.md$/.test(r)) || rutas[0]);
  }

  vaciar(nodo,
    h("section", { class: "ide-principal" }, doc, editor.nodo),
    h("aside", { class: "ide-arbol" }, h("div", { class: "ide-arbol-cabeza" }, h("b", { texto: "Archivos" })), arbol));
  nodo.classList.add("ide-arbol-derecha");

  await recargar();

  return {
    nodo,
    pedirReloj,
    recargar,
    parar: () => { vivo = false; },
  };
}

/** Opciones de sistemas para el selector según proyecto. */
export async function opcionesSistemas(repo, proyectos, cat) {
  const locales = (cat || []).map((m) => ({
    valor: `local:${m.id}`,
    id: m.id,
    modo: "local",
    repo: "",
    titulo: m.titulo || m.id,
    detalle: "editar · en este equipo",
  }));
  if (!repo) return locales;
  const p = (proyectos || []).find((x) => x.ruta === repo);
  const porId = new Map(locales.map((l) => [l.id, l]));
  const instalados = (p?.sistemas || []).map((id) => ({
    valor: `inst:${repo}:${id}`,
    id,
    modo: "instalado",
    repo,
    titulo: porId.get(id)?.titulo || id,
    detalle: `lectura · instalado en ${nombreDe(repo)}`,
  }));
  return [...locales, ...instalados];
}

export function parseValorSistema(valor) {
  if (!valor) return { modo: "", id: "", repo: "" };
  if (valor.startsWith("local:")) return { modo: "local", id: valor.slice(6), repo: "" };
  if (valor.startsWith("inst:")) {
    const resto = valor.slice(5);
    const i = resto.indexOf(":");
    if (i < 0) return { modo: "", id: "", repo: "" };
    return { modo: "instalado", repo: resto.slice(0, i), id: resto.slice(i + 1) };
  }
  return { modo: "local", id: valor, repo: "" };
}
