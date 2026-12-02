// Mis proyectos: lista organizada en carpetas (arrastrando), estado de sistemas,
// agentes vinculados y acceso directo al Editor.

import { obtener, enviar, catalogo } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

export const COLORES = [
  ["oro", "Oro", "#c9a800"],
  ["ambar", "Ámbar", "#f59e0b"],
  ["naranja", "Naranja", "#ea580c"],
  ["coral", "Coral", "#fb7185"],
  ["rojo", "Rojo", "#dc2626"],
  ["rosa", "Rosa", "#ec4899"],
  ["magenta", "Magenta", "#d946ef"],
  ["morado", "Morado", "#9333ea"],
  ["violeta", "Violeta", "#6366f1"],
  ["azul", "Azul", "#3b82f6"],
  ["celeste", "Celeste", "#0ea5e9"],
  ["cian", "Cian", "#06b6d4"],
  ["turquesa", "Turquesa", "#14b8a6"],
  ["verde", "Verde", "#10b981"],
  ["lima", "Lima", "#84cc16"],
  ["oliva", "Oliva", "#a3a322"],
  ["arena", "Arena", "#b8aa83"],
  ["gris", "Gris", "#78766e"],
];
const HEX_RE = /^#[0-9a-f]{6}$/i;
const MAPA_COLORES = new Map(COLORES.map(([id, , hex]) => [id, hex]));
const hexDeColor = (c) => (HEX_RE.test(String(c || "")) ? String(c).toLowerCase() : (MAPA_COLORES.get(c) || "#78766e"));
const estiloColor = (c) => `--etq:${hexDeColor(c)}`;
const claseColor = (c) => (MAPA_COLORES.has(c) ? `color-${c}` : "");
const SIN_CARPETA = "_sin";
const PREFERENCIAS = "uxyn-proyectos";
const ORG_VACIA = { carpetas: [], proyectos: {}, orden: [] };

export function estadoProyecto(p) {
  if (!p.existe) return insignia("carpeta no encontrada", "mal");
  if (p.alterados) return insignia(`${p.alterados} alterado(s)`, "mal");
  if (p.actualizables) return insignia(`${p.actualizables} actualización(es)`, "aviso");
  if (!p.sistemas.length) return insignia("sin sistemas");
  return insignia("al día", "bien");
}

const detalleSistemas = (p) => [p.sistemas.length ? `${p.sistemas.length} sistema(s)` : "Sin sistemas instalados",
  p.modo ? ` · ${MODOS[p.modo]?.titulo || p.modo}` : ""];

function monograma(nombre) {
  const ruido = /^(cli|code|vs|code\)?|\(vs)$/i;
  const partes = String(nombre || "").trim().split(/[\s/]+/).filter(Boolean);
  const utiles = partes.filter((p) => !ruido.test(p.replace(/[()]/g, "")));
  const base = utiles.length ? utiles : partes;
  if (!base.length) return "?";
  if (base.length === 1) return base[0].slice(0, 2).toUpperCase();
  return (base[0][0] + base[1][0]).toUpperCase();
}

// Tarjeta sencilla (la usa Inicio para los proyectos que piden atención).
export function tarjetaProyecto(p, ir, alQuitar) {
  const abrir = () => ir("proyecto", { ruta: p.ruta });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("div", {}, h("h3", { texto: p.nombre }), h("div", { class: "tenue", texto: p.grupo })), estadoProyecto(p)),
    h("div", { class: "tenue" }, detalleSistemas(p)),
    h("div", { class: "acciones" }, p.existe ? boton("Abrir", abrir, { clase: "primario pequeno" }) : null,
      alQuitar ? boton("Quitar de la lista", alQuitar, { clase: "fantasma pequeno" }) : null));
}

const atencion = (p) => !p.existe || p.alterados > 0 || p.actualizables > 0;
const gravedad = (p) => (!p.existe || p.alterados ? 0 : p.actualizables ? 1 : !p.sistemas.length ? 2 : 3);
const porNombre = (a, b) => a.nombre.localeCompare(b.nombre, "es", { sensitivity: "base" });

function leerPreferencias() {
  try { return JSON.parse(localStorage.getItem(PREFERENCIAS)) || {}; } catch { return {}; }
}
function guardarPreferencias(p) {
  try { localStorage.setItem(PREFERENCIAS, JSON.stringify(p)); } catch { /* sin almacenamiento */ }
}

function selectorColor(actual) {
  let elegido = String(actual || "oro").toLowerCase();
  const esPersonalizadoInicial = HEX_RE.test(elegido);
  const hexInicial = hexDeColor(elegido);

  const radios = COLORES.map(([valor, texto]) => h("input", {
    type: "radio",
    name: "color",
    value: valor,
    checked: !esPersonalizadoInicial && valor === elegido,
    "aria-label": texto,
  }));

  const radioCustom = h("input", {
    type: "radio",
    name: "color",
    value: "__custom__",
    checked: esPersonalizadoInicial,
    "aria-label": "Color personalizado",
  });
  const picker = h("input", {
    type: "color",
    class: "color-picker-nativo",
    value: hexInicial,
    "aria-label": "Elegir color personalizado",
  });
  const hexInput = h("input", {
    type: "text",
    class: "color-hex-input",
    value: hexInicial,
    maxlength: "7",
    placeholder: "#3b82f6",
    "aria-label": "Código hexadecimal",
  });
  const muestraCustom = h("label", {
    class: `muestra muestra-custom${esPersonalizadoInicial ? " activo" : ""}`,
    style: `--etq:${hexInicial}`,
    title: "Color personalizado",
  }, radioCustom, picker);

  function seleccionarCustom(hex) {
    const limpio = hex.toLowerCase();
    elegido = limpio;
    radioCustom.checked = true;
    picker.value = limpio;
    hexInput.value = limpio;
    muestraCustom.style.cssText = `--etq:${limpio}`;
    muestraCustom.classList.add("activo");
  }

  for (let i = 0; i < radios.length; i++) {
    const [valor, , hex] = COLORES[i];
    radios[i].addEventListener("change", () => {
      if (!radios[i].checked) return;
      elegido = valor;
      picker.value = hex;
      hexInput.value = hex;
      muestraCustom.style.cssText = `--etq:${hex}`;
      muestraCustom.classList.remove("activo");
    });
  }
  picker.addEventListener("input", () => seleccionarCustom(picker.value));
  hexInput.addEventListener("input", () => {
    const v = hexInput.value.trim();
    const conNumeral = v.startsWith("#") ? v : `#${v}`;
    if (HEX_RE.test(conNumeral)) seleccionarCustom(conNumeral);
  });

  return {
    nodo: h("div", { class: "selector-color-bloque" },
      h("div", { class: "colores", role: "radiogroup", "aria-label": "Color" },
        ...COLORES.map(([valor, texto, hex], i) => h("label", {
          class: `muestra color-${valor}`,
          style: `--etq:${hex}`,
          title: texto,
        }, radios[i]))),
      h("div", { class: "color-personalizado-fila" },
        muestraCustom,
        h("span", { class: "tenue", texto: "Personalizado:" }),
        hexInput)),
    valor: () => {
      const v = hexInput.value.trim();
      const conNumeral = v.startsWith("#") ? v : `#${v}`;
      if (radioCustom.checked && HEX_RE.test(conNumeral)) return conNumeral.toLowerCase();
      return elegido;
    },
  };
}

const botonIcono = (nombre, etiqueta, accion) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": etiqueta, title: etiqueta, "aria-haspopup": "menu" }, icono(nombre));
  b.addEventListener("click", () => accion(b));
  return b;
};

export async function vista(_params, { ir, recargar }) {
  const [lista, orgGuardada, conexionesDatos, cat] = await Promise.all([
    obtener("/api/proyectos"),
    obtener("/api/organizacion").catch(() => ORG_VACIA),
    obtener("/api/conexiones").catch(() => ({ agentes: [] })),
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
    return h("div", {}, cabecera("Proyectos", "Los proyectos que gestionas desde el panel."),
      vacio("Aún no hay proyectos", "Añade la carpeta de un proyecto, o una carpeta que contenga varios, y aparecerán aquí.",
        boton("Añadir proyectos", agregar, { clase: "primario", icono: "mas" })));
  }

  const info = (p) => org.proyectos[p.ruta] || { carpeta: null };
  const carpetaDe = (p) => (org.carpetas.some((c) => c.id === info(p).carpeta) ? info(p).carpeta : null);
  const agentesDe = (p) => agentesLista.filter((a) => (a.proyectos || []).includes(p.ruta));

  async function cambiar(ruta, datos, aviso) {
    org = await enviar(ruta, datos);
    pintar();
    if (aviso) avisar(aviso);
  }
  const mover = (rutas, carpeta, antes) => {
    const destino = org.carpetas.find((c) => c.id === carpeta);
    const cambia = rutas.some((r) => (info({ ruta: r }).carpeta || null) !== (carpeta || null));
    return cambiar("/api/organizacion/mover", { rutas, carpeta: carpeta || null, antes: antes || null },
      cambia ? (destino ? `Movido a «${destino.nombre}»` : "Movido a «Sin carpeta»") : "");
  };

  // Arrastrar y soltar ----------------------------------------------------------------------------------------------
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

  // Diálogos --------------------------------------------------------------------------------------------------------
  function editarCarpeta(c) {
    const nombre = h("input", { type: "text", value: c?.nombre || "", placeholder: "Por ejemplo: Clientes, Personales, Archivados", "aria-label": "Nombre de la carpeta" });
    const color = selectorColor(c?.color || "oro");
    return dialogo({ titulo: c ? `Editar la carpeta «${c.nombre}»` : "Nueva carpeta",
      contenido: h("div", { class: "pila" },
        h("p", { class: "tenue", texto: "Las carpetas solo ordenan esta lista: no mueven ni cambian nada en tu disco." }),
        h("label", { class: "campo" }, "Nombre", nombre), h("div", { class: "pila" }, h("b", { texto: "Color" }), color.nodo)),
      acciones: [{ texto: c ? "Guardar" : "Crear carpeta", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        await cambiar("/api/organizacion/carpeta", c ? { accion: "cambiar", id: c.id, nombre: nombre.value, color: color.valor() }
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
        org = await enviar("/api/organizacion/carpeta", { accion: "crear", nombre: nueva.value.trim(), color: "oro" });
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
      if (ok) await cambiar("/api/organizacion/carpeta", { accion: "borrar", id: c.id }, "Carpeta borrada");
    } },
  ];

  // Piezas ----------------------------------------------------------------------------------------------------------
  function estadoClase(p) {
    if (!p.existe || p.alterados) return "mal";
    if (p.actualizables) return "aviso";
    if (!p.sistemas.length) return "vacio";
    return "bien";
  }

  function estadoTexto(p) {
    if (!p.existe) return "Carpeta no encontrada";
    if (p.alterados) return `${p.alterados} alterado(s)`;
    if (p.actualizables) return `${p.actualizables} actualización(es)`;
    if (!p.sistemas.length) return "Sin sistemas instalados";
    return "Al día";
  }

  function bloqueSistemas(p) {
    if (!p.sistemas.length) return h("span", { class: "proyecto-meta-vacio", texto: "Sin sistemas" });
    const visibles = p.sistemas.slice(0, 3);
    const resto = p.sistemas.length - visibles.length;
    return h("span", { class: "proyecto-sistemas-linea", "aria-label": "Sistemas instalados" },
      ...visibles.map((id, idx) => {
        const nombre = tituloSistema.get(id) || id;
        return [
          idx > 0 ? h("span", { class: "proyecto-meta-sep", "aria-hidden": "true", texto: "·" }) : null,
          h("button", {
            type: "button",
            class: "proyecto-sistema-enlace",
            title: `Ver «${nombre}» en Editor`,
            onclick: (e) => {
              e.stopPropagation();
              ir("editor", { repo: p.ruta, sistema: `inst:${p.ruta}:${id}` });
            },
          }, nombre),
        ];
      }),
      resto > 0 ? h("span", { class: "proyecto-sistema-mas", texto: `+${resto}` }) : null);
  }

  function bloqueAgentes(p) {
    const suyos = agentesDe(p);
    if (!suyos.length) return null;
    return h("div", { class: "proyecto-agentes", title: `Agentes vinculados: ${suyos.map((a) => a.nombre).join(", ")}` },
      ...suyos.map((a) => h("span", { class: "proyecto-agente-mono", title: a.nombre, texto: monograma(a.nombre) })));
  }

  function tarjeta(p, nombreCarpeta) {
    const abrir = () => ir("proyecto", { ruta: p.ruta });
    const abrirEditor = (e) => { e.stopPropagation(); ir("editor", { repo: p.ruta }); };
    const agentesNodo = bloqueAgentes(p);
    const est = estadoClase(p);
    const estTxt = estadoTexto(p);
    const mostrarGrupoDisco = p.grupo && (!nombreCarpeta || p.grupo.toLowerCase() !== nombreCarpeta.toLowerCase());
    const necesitaAlerta = !p.existe || p.alterados > 0 || p.actualizables > 0;

    const btnEditor = p.existe ? h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: "Abrir en Editor",
      "aria-label": `Abrir ${p.nombre} en Editor`,
      onclick: abrirEditor,
    }, icono("editar")) : null;

    const btnMenu = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: `Opciones de ${p.nombre}`,
      "aria-label": `Opciones de ${p.nombre}`,
      "aria-haspopup": "menu",
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, opcionesProyecto(p)); },
    }, icono("puntos"));

    const el = h("article", {
      class: `proyecto proyecto-fila estado-${est}${p.existe ? " clicable" : ""}`,
      "aria-label": p.nombre,
      title: `${p.nombre} · ${estTxt}${p.modo ? ` · ${MODOS[p.modo]?.titulo || p.modo}` : ""}\n${p.ruta}`,
    },
      h("span", { class: "asa", title: "Arrastra para moverlo", "aria-hidden": "true" }, icono("asa")),
      h("span", { class: `proyecto-punto estado-${est}`, title: estTxt, "aria-hidden": "true" }),
      h("div", { class: "proyecto-fila-centro" },
        h("div", { class: "proyecto-fila-linea1" },
          h("strong", { class: "proyecto-fila-nombre", texto: p.nombre }),
          mostrarGrupoDisco ? h("span", { class: "proyecto-fila-disco", texto: p.grupo }) : null),
        h("div", { class: "proyecto-fila-linea2" },
          bloqueSistemas(p),
          p.error ? h("span", { class: "proyecto-meta-error", texto: `· ${p.error}` }) : null)),
      h("div", { class: "proyecto-fila-der" },
        necesitaAlerta ? estadoProyecto(p) : null,
        agentesNodo,
        p.existe
          ? h("div", { class: "proyecto-fila-acciones" }, btnEditor, btnMenu)
          : h("div", { class: "proyecto-fila-acciones" },
            boton("Quitar", (e) => { e?.stopPropagation?.(); quitar(p); }, { clase: "fantasma pequeno" }),
            btnMenu)));

    if (p.existe) {
      el.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        abrir();
      });
    }
    arrastrable(el, "proyecto", p.ruta);
    soltable(el, (a) => a.tipo === "proyecto" && a.valor !== p.ruta,
      (a) => mover([a.valor], carpetaDe(p), pref.orden === "manual" ? p.ruta : null));
    return el;
  }

  function seccion(c, ps) {
    const clave = c?.id || SIN_CARPETA;
    const plegada = pref.plegadas.includes(clave) && !filtrando();
    const plegar = () => {
      pref.plegadas = plegada ? pref.plegadas.filter((x) => x !== clave) : [...pref.plegadas, clave];
      guardarPreferencias(pref);
      pintar();
    };
    const nombreCarpeta = c ? c.nombre : "";
    const cuerpo = ps.length ? h("div", { class: "carpeta-lista" }, ps.map((p) => tarjeta(p, nombreCarpeta)))
      : h("div", { class: "soltar-aqui", texto: filtrando() ? "Ningún proyecto de esta carpeta coincide." : "Carpeta vacía: arrastra proyectos aquí." });
    const col = c?.color || "gris";
    const cab = h("div", { class: "carpeta-cabeza" },
      c ? h("span", { class: "asa", title: "Arrastra para ordenar las carpetas", "aria-hidden": "true" }, icono("asa")) : null,
      h("button", { type: "button", class: "carpeta-plegar", "aria-expanded": String(!plegada), onclick: plegar },
        h("span", { class: `chevron ${plegada ? "plegado" : ""}` }, icono("abajo")),
        h("span", { class: `punto grande ${claseColor(col)}`, style: estiloColor(col) }),
        h("span", { class: "carpeta-nombre", texto: c ? c.nombre : "Sin carpeta" }),
        h("span", { class: "contador", texto: String(ps.length) })),
      c ? botonIcono("puntos", `Opciones de la carpeta ${c.nombre}`, (b) => menu(b, opcionesCarpeta(c, ps))) : null);
    const el = h("section", { class: `carpeta ${claseColor(col)} ${c ? "" : "sin-carpeta"}`, style: c ? estiloColor(col) : null, "aria-label": c ? `Carpeta ${c.nombre}` : "Sin carpeta" },
      cab, plegada ? null : cuerpo);
    if (c) arrastrable(cab, "carpeta", c.id);
    soltable(el, (a) => a.tipo === "proyecto" || (a.tipo === "carpeta" && c && a.valor !== c.id), (a) => {
      if (a.tipo === "proyecto") return mover([a.valor], c?.id || null);
      const ids = org.carpetas.map((x) => x.id).filter((x) => x !== a.valor);
      ids.splice(ids.indexOf(c.id), 0, a.valor);
      return cambiar("/api/organizacion/carpetas/ordenar", { ids });
    });
    return el;
  }

  // Barra de herramientas y filtros ---------------------------------------------------------------------------------
  const filtrando = () => Boolean(filtros.texto || filtros.estado !== "todos");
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

  const zona = h("div", { class: "organizador" });
  function pintar() {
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
  }

  pintar();

  return h("div", { class: "mis-proyectos" },
    h("div", { class: "proyectos-cabecera-compacta" }, barraSuperior, barraFiltros),
    bandaAtencion,
    zona);
}
