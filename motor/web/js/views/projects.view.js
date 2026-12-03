// Mis proyectos: lista organizada en carpetas.

import { obtener, enviar, catalogo } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, vaciar, cabecera, boton, vacio, confirmar, avisar, dialogo, icono } from "../ui.js";
import { agregarProyectos } from "../explorer.js";
import { quitarProyecto } from "./remove-project.js";
import { claseColor, estiloColor, selectorColor } from "./projects.colors.js";
import { crearOrganizadorProyectos } from "./projects.organizer.js";

const PREFERENCIAS = "uxyn-proyectos";
const ORG_VACIA = { carpetas: [], proyectos: {}, orden: [] };

const atencion = (p) => !p.existe || p.alterados > 0 || p.actualizables > 0;
const gravedad = (p) => (!p.existe || p.alterados ? 0 : p.actualizables ? 1 : !p.sistemas.length ? 2 : 3);
const porNombre = (a, b) => a.nombre.localeCompare(b.nombre, getLocale(), { sensitivity: "base" });

function leerPreferencias() {
  try { return JSON.parse(localStorage.getItem(PREFERENCIAS)) || {}; } catch { return {}; }
}
function guardarPreferencias(p) {
  try { localStorage.setItem(PREFERENCIAS, JSON.stringify(p)); } catch { /* sin almacenamiento */ }
}

const botonIcono = (nombre, etiqueta, accion) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": etiqueta, title: etiqueta, "aria-haspopup": "menu" }, icono(nombre));
  b.addEventListener("click", () => accion(b));
  return b;
};

export async function vista(_params, { ir, recargar }) {
  const [lista, orgGuardada, conexionesDatos, cat] = await Promise.all([
    obtener("/api/projects"),
    obtener("/api/organization").catch(() => ORG_VACIA),
    obtener("/api/connections").catch(() => ({ agentes: [] })),
    catalogo(true).catch(() => []),
  ]);
  let org = orgGuardada;
  const agentesLista = conexionesDatos?.agentes || [];
  const tituloSistema = new Map((cat || []).map((m) => [m.id, m.titulo || m.id]));
  let arrastre = null;
  const pref = { orden: "manual", vista: "tarjetas", plegadas: [], ...leerPreferencias() };
  const filtros = { texto: "", estado: "todos" };

  const agregar = async () => { if ((await agregarProyectos()).length) recargar(); };
  if (!lista.length) {
    return h("div", {}, cabecera(t("projects.title"), t("projects.subtitle")),
      vacio("Aún no hay proyectos", "Añade la carpeta de un proyecto, o una carpeta que contenga varios, y aparecerán aquí.",
        boton("Añadir proyectos", agregar, { clase: "primario", icono: "mas" })));
  }

  const info = (p) => org.proyectos[p.ruta] || { carpeta: null };
  const carpetaDe = (p) => (org.carpetas.some((c) => c.id === info(p).carpeta) ? info(p).carpeta : null);
  const agentesDe = (p) => agentesLista.filter((a) => (a.proyectos || []).includes(p.ruta));

  const zona = h("div", { class: "organizador" });
  let pintar = () => {};

  async function cambiar(ruta, datos, aviso) {
    org = await enviar(ruta, datos);
    pintar();
    if (aviso) avisar(aviso);
  }
  const mover = (rutas, carpeta, antes) => {
    const destino = org.carpetas.find((c) => c.id === carpeta);
    const cambia = rutas.some((r) => (info({ ruta: r }).carpeta || null) !== (carpeta || null));
    return cambiar("/api/organization/move", { rutas, carpeta: carpeta || null, antes: antes || null },
      cambia ? (destino ? `Movido a «${destino.nombre}»` : "Movido a «Sin carpeta»") : "");
  };

  function arrastrable(el, tipo, valor) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      arrastre = { tipo, valor };
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(valor));
      el.classList.add("arrastrando");
      zona.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      arrastre = null;
      el.classList.remove("arrastrando");
      zona.classList.remove("arrastrando-proyecto", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  function soltable(el, acepta, alSoltar) {
    const sobreSiMismo = (e) => arrastre?.tipo === "proyecto" && e.target.closest?.(".proyecto.arrastrando");
    el.addEventListener("dragover", (e) => {
      if (!arrastre || !acepta(arrastre) || sobreSiMismo(e)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!arrastre || !acepta(arrastre) || sobreSiMismo(e)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = arrastre;
      arrastre = null;
      Promise.resolve(alSoltar(a)).catch((err) => avisar(err.message || String(err), "mal"));
    });
  }

  function editarCarpeta(c) {
    const nombre = h("input", { type: "text", value: c?.nombre || "", placeholder: "Por ejemplo: Clientes, Personales, Archivados", "aria-label": "Nombre de la carpeta" });
    const color = selectorColor(c?.color || "oro");
    return dialogo({ titulo: c ? `Editar la carpeta «${c.nombre}»` : "Nueva carpeta",
      contenido: h("div", { class: "pila" },
        h("p", { class: "tenue", texto: "Las carpetas solo ordenan esta lista: no mueven ni cambian nada en tu disco." }),
        h("label", { class: "campo" }, "Nombre", nombre), h("div", { class: "pila" }, h("b", { texto: "Color" }), color.nodo)),
      acciones: [{ texto: c ? "Guardar" : "Crear carpeta", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        await cambiar("/api/organization/folder", c ? { accion: "cambiar", id: c.id, nombre: nombre.value, color: color.valor() }
          : { accion: "crear", nombre: nombre.value, color: color.valor() });
        return org.carpetas.find((x) => x.nombre.toLowerCase() === nombre.value.trim().toLowerCase())?.id || true;
      } }] });
  }

  function elegirCarpeta(p) {
    const opciones = [{ id: "", nombre: "Sin carpeta", color: "gris" }, ...org.carpetas];
    const actual = carpetaDe(p) || "";
    const radios = opciones.map((c) => h("input", { type: "radio", name: "carpeta-destino", value: c.id, checked: c.id === actual }));
    const nueva = h("input", { type: "text", placeholder: "…o escribe el nombre de una carpeta nueva", "aria-label": "Carpeta nueva" });
    return dialogo({ titulo: `Mover ${p.nombre}`, contenido: h("div", { class: "pila" },
      h("ul", { class: "lista desplazable" }, opciones.map((c, i) => h("li", {}, h("label", { class: "casilla carpeta-opcion" },
        radios[i], h("span", { class: `punto ${claseColor(c.color)}`, style: estiloColor(c.color) }), h("span", { texto: c.nombre }))))), nueva),
      acciones: [{ texto: "Mover", clase: "primario", accion: async () => {
        let destino = radios.find((r) => r.checked)?.value || "";
        if (nueva.value.trim()) {
          org = await enviar("/api/organization/folder", { accion: "crear", nombre: nueva.value.trim(), color: "oro" });
          destino = org.carpetas[org.carpetas.length - 1].id;
        }
        await mover([p.ruta], destino || null);
        return true;
      } }] });
  }

  const quitar = async (p) => {
    const r = await quitarProyecto({ ruta: p.ruta, nombre: p.nombre });
    if (!r) return;
    recargar();
  };

  const opcionesProyecto = (p) => [
    p.existe ? { texto: "Abrir proyecto", icono: "flecha", accion: () => ir("proyecto", { ruta: p.ruta }) } : null,
    p.existe ? { texto: "Abrir en Editor", icono: "editar", accion: () => ir("editor", { repo: p.ruta }) } : null,
    { texto: "Mover a carpeta…", icono: "carpeta", accion: () => elegirCarpeta(p) },
    { texto: "Copiar la ruta", icono: "copiar", accion: async () => {
      try { await navigator.clipboard.writeText(p.ruta); avisar("Ruta copiada"); } catch { avisar(p.ruta); }
    } },
    "-",
    { texto: "Quitar…", icono: "cerrar", peligro: true, accion: () => quitar(p) },
  ];

  const opcionesCarpeta = (c, ps) => [
    { texto: "Cambiar nombre o color…", icono: "editar", accion: () => editarCarpeta(c) },
    "-",
    { texto: "Borrar la carpeta", icono: "basura", peligro: true, accion: async () => {
      const ok = await confirmar({ titulo: `Borrar la carpeta «${c.nombre}»`, si: "Borrar carpeta",
        texto: ps.length ? `Sus ${ps.length} proyecto(s) pasan a «Sin carpeta». No se borra nada de tu disco.` : "Está vacía. No se borra nada de tu disco." });
      if (ok) await cambiar("/api/organization/folder", { accion: "borrar", id: c.id }, "Carpeta borrada");
    } },
  ];

  const filtrando = () => Boolean(filtros.texto || filtros.estado !== "todos");

  const organizador = crearOrganizadorProyectos({
    ir, org, pref, filtrando, carpetaDe, mover, cambiar,
    arrastrable, soltable, agentesDe, tituloSistema,
    opcionesProyecto, opcionesCarpeta, botonIcono, quitar,
    guardarPreferencias, pintar: () => pintar(),
  });
  const { seccion } = organizador;

  function pasa(p) {
    if (filtros.texto) {
      const sisNombres = (p.sistemas || []).map((id) => `${id} ${tituloSistema.get(id) || ""}`).join(" ");
      const agNombres = agentesDe(p).map((a) => a.nombre).join(" ");
      const bolsa = `${p.nombre} ${p.grupo} ${sisNombres} ${agNombres}`.toLowerCase();
      if (!bolsa.includes(filtros.texto)) return false;
    }
    if (filtros.estado === "atencion") return atencion(p);
    if (filtros.estado === "al-dia") return !atencion(p) && p.sistemas.length > 0;
    if (filtros.estado === "sin-sistemas") return p.existe && !p.sistemas.length;
    return true;
  }
  function ordenar(ps) {
    if (pref.orden === "nombre") return [...ps].sort(porNombre);
    if (pref.orden === "estado") return [...ps].sort((a, b) => gravedad(a) - gravedad(b) || porNombre(a, b));
    const pos = new Map(org.orden.map((r, i) => [r, i]));
    return [...ps].sort((a, b) => (pos.get(a.ruta) ?? Infinity) - (pos.get(b.ruta) ?? Infinity) || porNombre(a, b));
  }

  const buscar = h("input", { type: "search", class: "proyectos-buscar", placeholder: "Buscar proyecto, sistema o agente…", "aria-label": "Buscar proyecto" });
  buscar.addEventListener("input", () => { filtros.texto = buscar.value.trim().toLowerCase(); pintar(); });
  const orden = h("select", { class: "proyectos-orden", "aria-label": "Ordenar" },
    [["manual", "Orden: manual"], ["nombre", "Orden: nombre"], ["estado", "Orden: atención"]]
      .map(([v, t]) => h("option", { value: v, selected: v === pref.orden, texto: t })));
  orden.addEventListener("change", () => { pref.orden = orden.value; guardarPreferencias(pref); pintar(); });
  const vistas = [["tarjetas", "rejilla", "Ver en 2 columnas"], ["lista", "lista", "Ver como lista"]].map(([v, ic, t]) => {
    const b = h("button", { type: "button", class: "boton pequeno solo-icono", "aria-label": t, title: t, "aria-pressed": String(pref.vista === v) }, icono(ic));
    b.addEventListener("click", () => {
      pref.vista = v;
      guardarPreferencias(pref);
      for (const x of vistas) x.setAttribute("aria-pressed", String(x === b));
      pintar();
    });
    return b;
  });
  const nuevaCarpeta = async () => { await editarCarpeta(null); };
  const barraSuperior = h("div", { class: "proyectos-barra-superior" },
    h("div", { class: "proyectos-barra-izq" },
      buscar,
      orden,
      h("div", { class: "conmutador-vista", role: "group", "aria-label": "Vista" }, vistas)),
    h("div", { class: "proyectos-barra-der" },
      boton("Nueva carpeta", nuevaCarpeta, { clase: "pequeno", icono: "carpeta" }),
      boton("Añadir proyectos", agregar, { clase: "primario pequeno", icono: "mas" })));

  const bandaAtencion = h("div", { class: "proyectos-atencion" });
  function pintarAtencion() {
    const alterados = lista.filter((p) => !p.existe || p.alterados > 0).length;
    const actualizables = lista.filter((p) => p.existe && !p.alterados && p.actualizables > 0).length;
    const total = alterados + actualizables;
    if (!total) {
      vaciar(bandaAtencion);
      bandaAtencion.hidden = true;
      return;
    }
    bandaAtencion.hidden = false;
    const partes = [];
    if (alterados) partes.push(`${alterados} con alerta`);
    if (actualizables) partes.push(`${actualizables} con actualización`);
    const enFiltro = filtros.estado === "atencion";
    vaciar(bandaAtencion,
      h("div", { class: `banda ${alterados ? "mal" : "aviso"} fila separada` },
        h("span", { texto: `${total} proyecto${total === 1 ? "" : "s"} necesita${total === 1 ? "" : "n"} atención (${partes.join(" · ")})` }),
        boton(enFiltro ? "Ver todos" : "Filtrar pendientes", () => {
          filtros.estado = enFiltro ? "todos" : "atencion";
          pintar();
        }, { clase: "pequeno" })));
  }

  const barraFiltros = h("div", { class: "proyectos-filtros-fila" });
  function pintarFiltros() {
    const nAtencion = lista.filter(atencion).length;
    const nAlDia = lista.filter((p) => !atencion(p) && p.sistemas.length > 0).length;
    const nSin = lista.filter((p) => p.existe && !p.sistemas.length).length;
    const estados = [
      ["todos", "Todos", lista.length, ""],
      ["atencion", "Atención", nAtencion, nAtencion ? "alerta" : ""],
      ["al-dia", "Al día", nAlDia, ""],
      ["sin-sistemas", "Sin sistemas", nSin, ""],
    ];
    const pildorasEstado = h("div", { class: "proyectos-pildoras", role: "group", "aria-label": "Filtrar por estado" },
      ...estados.map(([val, label, cuenta, tono]) => h("button", {
        type: "button",
        class: `proyecto-pildora${tono ? ` ${tono}` : ""}`,
        "aria-pressed": String(filtros.estado === val),
        onclick: () => { filtros.estado = val; pintar(); },
      }, h("span", { texto: label }), h("span", { class: "proyecto-pildora-num", texto: String(cuenta) }))));

    vaciar(barraFiltros,
      pildorasEstado,
      filtrando() ? h("button", { type: "button", class: "enlace", texto: "Quitar filtros", onclick: () => {
        filtros.texto = buscar.value = ""; filtros.estado = "todos"; pintar();
      } }) : null);
  }

  pintar = () => {
    zona.classList.toggle("vista-lista", pref.vista === "lista");
    pintarAtencion();
    pintarFiltros();
    const visibles = ordenar(lista.filter(pasa));
    const secciones = org.carpetas.map((c) => seccion(c, visibles.filter((p) => carpetaDe(p) === c.id)))
      .filter((s, i) => !filtrando() || visibles.some((p) => carpetaDe(p) === org.carpetas[i].id));
    const sueltos = visibles.filter((p) => !carpetaDe(p));
    if (sueltos.length || (org.carpetas.length && !filtrando())) secciones.push(seccion(null, sueltos));
    vaciar(zona, secciones, visibles.length ? null
      : h("div", { class: "vacio" }, h("h3", { texto: "Ningún proyecto coincide" }), h("p", { texto: "Prueba con otra búsqueda o quita los filtros." })));
  };

  pintar();

  return h("div", { class: "mis-proyectos" },
    h("div", { class: "proyectos-cabecera-compacta" }, barraSuperior, barraFiltros),
    bandaAtencion,
    zona);
}