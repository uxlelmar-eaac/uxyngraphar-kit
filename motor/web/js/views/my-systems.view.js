// Sistemas: catálogo (local, web, papelera, archivados).

import { obtener, enviar } from "../api.js";
import { t } from "../i18n/index.js";
import { h, vaciar, boton, vacio, avisar, icono } from "../ui.js";
import { FAMILIAS } from "./creator-editor.js";
import {
  RAIZ, TODOS, PAPELERA, sinTildes, porTitulo,
  leerPreferencias, guardarPreferencias,
} from "./my-systems.prefs.js";
import { crearDialogosMisSistemas } from "./my-systems.dialogs.js";
import { crearAccionesMisSistemas } from "./my-systems.actions.js";
import { crearArbolMisSistemas } from "./my-systems.tree.js";
import { crearTarjetaSistema } from "./my-systems.card.js";
import { pintarPapelera } from "./my-systems.trash.js";

export async function vista(params, { ir }) {
  let datos = await obtener("/api/my-systems");
  let proyectos = [];
  let borradores = null;
  const pref = { orden: "manual", plegadas: [], ...leerPreferencias() };
  let actual = params.carpeta || pref.carpeta || TODOS;
  const filtros = { texto: "", familia: "", archivo: "" };
  const elegidos = new Set();
  let arrastre = null;

  obtener("/api/projects").then((l) => { proyectos = l || []; pintar(); }).catch(() => {});

  const carpeta = (id) => datos.carpetas.find((c) => c.id === id);
  const hijas = (padre) => datos.carpetas.filter((c) => (c.padre || null) === padre);
  const ruta = (id) => {
    const partes = [];
    for (let c = carpeta(id); c; c = carpeta(c.padre)) partes.unshift(c.nombre);
    return partes;
  };
  const ancestros = (id) => {
    const salida = [];
    for (let c = carpeta(id); c; c = carpeta(c.padre)) salida.unshift(c);
    return salida;
  };
  const descendientes = (id) => {
    const salida = new Set();
    const pendientes = [id];
    while (pendientes.length) for (const c of hijas(pendientes.pop())) if (!salida.has(c.id)) { salida.add(c.id); pendientes.push(c.id); }
    return salida;
  };
  const instaladoEn = (id) => {
    const lista = proyectos.filter((p) => p.existe && (p.sistemas || []).includes(id)).map((p) => p.nombre);
    return lista.length ? lista : (datos.sistemas.find((s) => s.id === id)?.instalado || []);
  };
  const nombreCarpeta = (id) => (id ? `«${ruta(id).join(" / ")}»` : "«Sin carpeta»");
  const cuantos = (id) => datos.sistemas.filter((s) => (s.carpeta || null) === id).length;

  async function recargar(nuevos) {
    datos = nuevos && nuevos.sistemas ? nuevos : await obtener("/api/my-systems");
    if (actual !== TODOS && actual !== RAIZ && actual !== PAPELERA && !carpeta(actual)) actual = TODOS;
    for (const id of [...elegidos]) if (!datos.sistemas.some((s) => s.id === id)) elegidos.delete(id);
    pintar();
  }
  const cambiar = async (rutaApi, cuerpo, aviso) => {
    await enviar(rutaApi, cuerpo);
    await recargar();
    if (aviso) avisar(aviso);
  };
  const mover = (ids, destino, antes = null) => {
    const cambia = ids.some((id) => (datos.sistemas.find((s) => s.id === id)?.carpeta || null) !== (destino || null));
    return cambiar("/api/my-systems/move", { ids, carpeta: destino || null, antes },
      cambia ? `${ids.length === 1 ? ids[0] : `${ids.length} sistemas`} → ${nombreCarpeta(destino)}` : "");
  };
  const moverCarpeta = (id, padre) => cambiar("/api/my-systems/folder", { accion: "mover", id, padre: padre || null },
    `Carpeta movida a ${padre ? nombreCarpeta(padre) : "la raíz"}`);

  const contenido = h("div", { class: "mis-sistemas-contenido" });
  const zona = h("div", { class: `mis-sistemas${pref.arbolColapsado ? " arbol-colapsado" : ""}` }, contenido);

  function arrastrable(el, tipo, valor) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      arrastre = { tipo, valor: tipo === "sistema" && elegidos.has(valor) && elegidos.size > 1 ? [...elegidos] : valor };
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(valor));
      el.classList.add("arrastrando");
      zona.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      arrastre = null;
      el.classList.remove("arrastrando");
      zona.classList.remove("arrastrando-sistema", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  function soltable(el, acepta, alSoltar) {
    el.addEventListener("dragover", (e) => {
      if (!arrastre || !acepta(arrastre)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!arrastre || !acepta(arrastre)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = arrastre;
      arrastre = null;
      Promise.resolve(alSoltar(a)).catch((err) => avisar(err.message || String(err), "mal"));
    });
  }
  const idsDe = (a) => (Array.isArray(a.valor) ? a.valor : [a.valor]);
  const aceptaEnCarpeta = (destino) => (a) => (a.tipo === "sistema")
    || (a.tipo === "carpeta" && a.valor !== destino && !descendientes(a.valor).has(destino) && (carpeta(a.valor)?.padre || null) !== destino);
  const soltarEnCarpeta = (destino) => (a) => (a.tipo === "sistema" ? mover(idsDe(a), destino) : moverCarpeta(a.valor, destino));

  async function consultarBorradores() {
    if (borradores) return borradores;
    try {
      const cuenta = await obtener("/api/account");
      borradores = cuenta?.tipo === "sesion" ? await obtener("/api/creator/drafts") : [];
    } catch { borradores = []; }
    return borradores;
  }

  const dialogosApi = {};
  const dialogos = crearDialogosMisSistemas({
    datos, recargar, cambiar, mover, moverCarpeta, carpeta, hijas, descendientes, nombreCarpeta,
  });
  Object.assign(dialogosApi, dialogos);
  const { moverDialogo } = dialogos;

  let acciones = crearAccionesMisSistemas({
    datos, proyectos,
    setProyectos: (p) => { proyectos = p; },
    recargar, pintar: () => pintar(), elegidos, instaladoEn, consultarBorradores, ir, moverDialogo,
  });

  const arbolUi = crearArbolMisSistemas({
    datos, pref, getActual: () => actual, setActual: (id) => { actual = id; }, elegidos, pintar: () => pintar(),
    hijas, cuantos, soltable, arrastrable, aceptaEnCarpeta, soltarEnCarpeta,
    dialogos: dialogosApi, carpeta,
  });
  zona.append(arbolUi.arbol);

  const barraSeleccion = h("div", { class: "barra-seleccion", hidden: true });
  function pintarSeleccion() {
    barraSeleccion.hidden = !elegidos.size;
    if (!elegidos.size) return;
    vaciar(barraSeleccion, h("b", { texto: `${elegidos.size} elegido(s)` }),
      boton("Mover a…", () => moverDialogo([...elegidos]), { clase: "pequeno", icono: "carpeta" }),
      boton("Archivar", () => acciones.archivar([...elegidos], true), { clase: "pequeno", icono: "lista", titulo: "Ocultarlos de Sistemas sin borrar nada" }),
      boton("Eliminar…", () => acciones.eliminar([...elegidos]), { clase: "pequeno peligro", icono: "basura" }),
      boton("Quitar la selección", () => { elegidos.clear(); pintar(); }, { clase: "fantasma pequeno" }));
  }

  const { tarjeta: tarjetaFn } = crearTarjetaSistema({
    getActual: () => actual, filtros, ruta, instaladoEn, elegidos, pintarSeleccion, arrastrable, soltable, idsDe,
    mover, moverDialogo, accionPrincipal: acciones.accionPrincipal, opcionesSistema: acciones.opcionesSistema,
    ir, traer: acciones.traer, editarEnEditor: acciones.editarEnEditor, avisar,
  });

  const pasa = (s) => (!filtros.familia || s.familia === filtros.familia)
    && (!filtros.archivo
      || (filtros.archivo === "archivados" && s.archivado)
      || (filtros.archivo === "taller" && !s.archivado && s.estado !== "papelera")
      || (["local", "web", "papelera"].includes(filtros.archivo) && s.estado === filtros.archivo))
    && (!filtros.texto || `${s.titulo} ${sinTildes(s.titulo)} ${s.id} ${s.descripcion}`.toLowerCase().includes(filtros.texto));
  function ordenar(lista) {
    if (pref.orden === "titulo") return [...lista].sort(porTitulo);
    if (pref.orden === "estado") return [...lista].sort((a, b) => b.errores.length - a.errores.length || porTitulo(a, b));
    if (pref.orden === "familia") return [...lista].sort((a, b) => a.familia.localeCompare(b.familia) || porTitulo(a, b));
    return lista;
  }

  const buscar = h("input", { type: "search", class: "sistemas-buscar", placeholder: "Buscar título o id…", "aria-label": "Buscar sistema" });
  buscar.addEventListener("input", () => { filtros.texto = buscar.value.trim().toLowerCase(); pintar(); });
  const familia = h("select", { class: "sistemas-sel", "aria-label": "Filtrar por familia" }, h("option", { value: "", texto: "Familias" }),
    Object.entries(FAMILIAS).map(([v, t]) => h("option", { value: v, texto: t })));
  familia.addEventListener("change", () => { filtros.familia = familia.value; pintar(); });
  const orden = h("select", { class: "sistemas-sel", "aria-label": "Ordenar" },
    [["manual", "Orden: manual"], ["titulo", "Orden: título"], ["estado", "Orden: pendientes"], ["familia", "Orden: familia"]]
      .map(([v, t]) => h("option", { value: v, selected: v === pref.orden, texto: t })));
  orden.addEventListener("change", () => { pref.orden = orden.value; guardarPreferencias(pref); pintar(); });
  const archivo = h("select", { class: "sistemas-sel", "aria-label": "Filtrar por estado" },
    [["", "Todos"], ["taller", "Visibles"], ["archivados", "Archivados"], ["local", "En este equipo"], ["web", "Solo web"], ["papelera", "Papelera"]].map(([v, t]) => h("option", { value: v, texto: t })));
  archivo.addEventListener("change", () => { filtros.archivo = archivo.value; pintar(); });

  const btnMostrarArbol = h("button", {
    type: "button",
    class: "boton pequeno arbol-mostrar-btn",
    title: "Mostrar carpetas",
    onclick: () => alternarArbol(false),
  }, icono("carpeta"), h("span", { texto: "Carpetas" }));

  function alternarArbol(colapsar) {
    pref.arbolColapsado = Boolean(colapsar);
    guardarPreferencias(pref);
    zona.classList.toggle("arbol-colapsado", pref.arbolColapsado);
    btnMostrarArbol.hidden = !pref.arbolColapsado;
  }
  btnMostrarArbol.hidden = !pref.arbolColapsado;
  arbolUi.bindAlternarArbol(alternarArbol);

  const barraSuperior = h("div", { class: "sistemas-cabecera-compacta" },
    h("div", { class: "sistemas-barra-izq" }, buscar, familia, archivo, orden),
    h("div", { class: "sistemas-barra-der" },
      boton("Nueva carpeta", () => dialogos.nuevaCarpeta(carpeta(actual) ? actual : null), { clase: "pequeno", icono: "carpeta" }),
      boton("Crear sistema", () => ir("creador"), { clase: "primario pequeno", icono: "mas" }),
      btnMostrarArbol));

  function pintar() {
    arbolUi.pintarArbol();

    if (actual === PAPELERA) {
      const cuerpo = h("div", { class: "pila" });
      vaciar(contenido,
        h("div", { class: "fila separada sistemas-subtitulo-fila" },
          h("h2", {}, icono("basura"), " ", t("my_systems.trash"))),
        cuerpo);
      pintarPapelera(cuerpo, recargar).catch((e) => vaciar(cuerpo, h("div", { class: "banda mal", texto: e.message })));
      return;
    }

    const filtrando = Boolean(filtros.texto || filtros.familia || filtros.archivo);
    const enCarpeta = actual === RAIZ ? null : actual;
    const lista = ordenar(datos.sistemas.filter((s) => pasa(s) && (filtrando || actual === TODOS || (s.carpeta || null) === enCarpeta)));
    const manual = pref.orden === "manual" && !filtrando && actual !== TODOS;
    const titulo = actual === TODOS ? "Todos tus sistemas" : actual === RAIZ ? "Sin carpeta" : ruta(actual).join(" / ");
    const subcarpetas = actual === TODOS || filtrando ? [] : hijas(enCarpeta);
    const tituloNodo = carpeta(actual)
      ? h("div", { class: "migas sistemas-titulo-unico" },
        h("button", { type: "button", class: "enlace", texto: "Sistemas", onclick: () => arbolUi.elegir(TODOS) }),
        ancestros(actual).map((c, i, todos) => [h("span", { class: "tenue", texto: "/" }), i === todos.length - 1 ? h("b", { texto: c.nombre })
          : h("button", { type: "button", class: "enlace", texto: c.nombre, onclick: () => arbolUi.elegir(c.id) })]))
      : h("h2", { texto: titulo });
    const cuerpo = lista.length || subcarpetas.length ? h("div", { class: "rejilla" },
      subcarpetas.map((c) => {
        const t = h("button", { type: "button", class: "tarjeta carpeta-tarjeta", onclick: () => arbolUi.elegir(c.id) },
          icono("carpeta"), h("span", { class: "nodo-nombre", texto: c.nombre }), h("span", { class: "contador", texto: String(cuantos(c.id)) }));
        soltable(t, aceptaEnCarpeta(c.id), soltarEnCarpeta(c.id));
        return t;
      }),
      lista.map((s) => tarjetaFn(s, manual)))
      : (datos.sistemas.length ? h("div", { class: "soltar-aqui sistemas-vacio-lleno", texto: filtrando ? "Ningún sistema coincide con la búsqueda." : "Carpeta vacía: arrastra sistemas aquí o usa «Mover a…»." })
        : vacio("Aún no tienes sistemas", "Crea tu primer sistema y aparecerá aquí.", boton("Crear sistema", () => ir("creador"), { clase: "primario", icono: "mas" })));
    if (!lista.length && datos.sistemas.length && !filtrando && actual !== TODOS) soltable(cuerpo, aceptaEnCarpeta(enCarpeta), soltarEnCarpeta(enCarpeta));
    vaciar(contenido,
      h("div", { class: "fila separada sistemas-subtitulo-fila" },
        tituloNodo,
        h("span", { class: "tenue sistemas-cuenta", texto: filtrando ? `${lista.length} de ${datos.sistemas.length}` : `${lista.length} sistema(s)` })),
      barraSeleccion,
      h("div", { class: "sistemas-scroll" },
        cuerpo,
        manual && lista.length > 1 ? h("p", { class: "tenue pista", texto: "Arrastra un sistema sobre otro para ordenarlos, o sobre una carpeta para moverlo." }) : null));
    pintarSeleccion();
  }

  pintar();
  return h("div", { class: "sistemas-vista" }, barraSuperior, zona);
}