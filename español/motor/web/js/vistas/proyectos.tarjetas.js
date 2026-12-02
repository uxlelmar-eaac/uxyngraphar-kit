/** proyectos.tarjetas */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, elegirVarios, pedirDatos, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

import * as _pre from "./proyectos.pasos.js";
import { COLORES, SIN_CARPETA, PREFERENCIAS, ORG_VACIA, estadoProyecto, detalleSistemas, tarjetaProyecto, atencion, gravedad, porNombre, aSlug, leerPreferencias, guardarPreferencias, selectorColor, botonIcono } from "./proyectos.pasos.js";

export function instalar_tarjetas(s) {
  const _p = _pre;

function elegirCarpeta(p) {
    const opciones = [{ id: "", nombre: "Sin carpeta", color: "gris" }, ...s.org.carpetas];
    const actual = s.carpetaDe(p) || "";
    const radios = opciones.map((c) => h("input", { type: "radio", name: "carpeta-destino", value: c.id, checked: c.id === actual }));
    const nueva = h("input", { type: "text", placeholder: "…o escribe el nombre de una carpeta nueva", "aria-label": "Carpeta nueva" });
    return dialogo({ titulo: `Mover ${p.nombre}`, contenido: h("div", { class: "pila" },
      h("ul", { class: "lista desplazable" }, opciones.map((c, i) => h("li", {}, h("label", { class: "casilla carpeta-opcion" },
        radios[i], h("span", { class: `punto color-${c.color}` }), h("span", { texto: c.nombre }))))), nueva),
    acciones: [{ texto: "Mover", clase: "primario", accion: async () => {
      let destino = radios.find((r) => r.checked)?.value || "";
      if (nueva.value.trim()) {
        org = await enviar("/api/organizacion/carpeta", { accion: "crear", nombre: nueva.value.trim(), color: "oro" });
        destino = s.org.carpetas[s.org.carpetas.length - 1].id;
      }
      await s.mover([p.ruta], destino || null);
      return true;
    } }] });
  }
  s.elegirCarpeta = elegirCarpeta;

async function anadirAGrupo(p) {
    const nombres = Object.keys(s.grupos).filter((n) => !s.grupos[n].includes(p.ruta));
    if (!nombres.length) { avisar("No hay otro grupo al que añadirlo. Crea uno en «Grupos», al final de la página."); return; }
    const radios = nombres.map((n, i) => h("input", { type: "radio", name: "grupo-destino", value: n, checked: i === 0 }));
    const nombre = await dialogo({ titulo: `Añadir ${p.nombre} a un grupo`, contenido: h("ul", { class: "lista" }, nombres.map((n, i) =>
      h("li", {}, h("label", { class: "casilla carpeta-opcion" }, radios[i], h("span", {}, h("b", { texto: n }),
        h("div", { class: "tenue", texto: s.grupos[n].map((r) => r.split(/[\\/]/).pop()).join(" · ") })))))),
    acciones: [{ texto: "Añadir", clase: "primario", accion: () => radios.find((r) => r.checked)?.value }] });
    if (nombre) await s.guardarGrupo(nombre, [...s.grupos[nombre], p.ruta], `Añadido al grupo «${nombre}»`);
  }
  s.anadirAGrupo = anadirAGrupo;

async function guardarGrupo(nombre, rutas, aviso) {
    await enviar("/api/grupos/guardar", { nombre, rutas });
    grupos = await obtener("/api/grupos");
    s.pintar();
    s.pintarGrupos();
    if (aviso) avisar(aviso);
  }
  s.guardarGrupo = guardarGrupo;

const quitar = async (p) => {
    const r = await quitarProyecto({ ruta: p.ruta, nombre: p.nombre });
    if (!r) return;
    grupos = await obtener("/api/grupos").catch(() => s.grupos);
    s.recargar();
  };
  s.quitar = quitar;

const opcionesProyecto = (p) => [
    p.existe ? { texto: "Abrir", icono: "flecha", accion: () => s.ir("proyecto", { ruta: p.ruta }) } : null,
    { texto: "Mover a carpeta…", icono: "carpeta", accion: () => s.elegirCarpeta(p) },
    { texto: "Etiquetas…", icono: "etiqueta", accion: () => s.editarEtiquetasDe(p) },
    { texto: "Añadir a un grupo…", icono: "conexiones", accion: () => s.anadirAGrupo(p) },
    { texto: "Copiar la ruta", icono: "copiar", accion: async () => {
      try { await navigator.clipboard.writeText(p.ruta); avisar("Ruta copiada"); } catch { avisar(p.ruta); }
    } },
    "-",
    { texto: "Quitar…", icono: "cerrar", peligro: true, accion: () => s.quitar(p) },
  ];
  s.opcionesProyecto = opcionesProyecto;

async function crearGrupoDeCarpeta(c, ps) {
    const datos = await pedirDatos({ titulo: `Crear un grupo con «${c.nombre}»`,
      explicacion: `Un grupo actualiza y verifica de una vez sus proyectos (${ps.map((p) => p.nombre).join(", ")}). La carpeta sigue igual.`,
      campos: [{ nombre: "nombre", etiqueta: "Nombre del grupo", valor: aSlug(c.nombre) }], si: "Crear grupo" });
    if (!datos) return;
    await s.guardarGrupo(aSlug(datos.nombre), ps.map((p) => p.ruta), "Grupo creado");
  }
  s.crearGrupoDeCarpeta = crearGrupoDeCarpeta;

const opcionesCarpeta = (c, ps) => [
    { texto: "Cambiar nombre o color…", icono: "editar", accion: () => s.editarCarpeta(c) },
    ps.filter((p) => p.existe).length >= 2 ? { texto: "Crear un grupo con estos proyectos…", icono: "conexiones",
      accion: () => s.crearGrupoDeCarpeta(c, ps.filter((p) => p.existe)) } : null,
    "-",
    { texto: "Borrar la carpeta", icono: "basura", peligro: true, accion: async () => {
      const ok = await confirmar({ titulo: `Borrar la carpeta «${c.nombre}»`, si: "Borrar carpeta",
        texto: ps.length ? `Sus ${ps.length} proyecto(s) pasan a «Sin carpeta». No se borra nada de tu disco.` : "Está vacía. No se borra nada de tu disco." });
      if (ok) await s.cambiar("/api/organizacion/carpeta", { accion: "borrar", id: c.id }, "Carpeta borrada");
    } },
  ];
  s.opcionesCarpeta = opcionesCarpeta;

function chipEtiqueta(nombre, quitarla) {
    return h("span", { class: `chip color-${s.colorEtiqueta(nombre)}` }, h("span", { class: "punto" }), nombre,
      quitarla ? h("button", { type: "button", class: "chip-quitar", "aria-label": `Quitar la etiqueta ${nombre}`, title: "Quitar etiqueta",
        onclick: (e) => { e.stopPropagation(); quitarla(); } }, icono("cerrar")) : null);
  }
  s.chipEtiqueta = chipEtiqueta;

function tarjeta(p) {
    const i = s.info(p);
    const suyos = s.gruposDe(p);
    const abrir = () => s.ir("proyecto", { ruta: p.ruta });
    const el = h("article", { class: "tarjeta tarjeta-item proyecto", "aria-label": p.nombre },
      h("div", { class: "proyecto-cabeza" },
        h("span", { class: "asa", title: "Arrastra para moverlo", "aria-hidden": "true" }, icono("asa")),
        h("div", { class: "proyecto-titulo" }, h("h3", { texto: p.nombre }),
          h("div", { class: "tenue proyecto-ruta", title: p.ruta }, icono("carpeta"), h("span", { texto: p.grupo }))),
        botonIcono("puntos", `Opciones de ${p.nombre}`, (b) => menu(b, s.opcionesProyecto(p)))),
      h("div", { class: "proyecto-estado" }, estadoProyecto(p), p.sistemas.length || p.modo ? h("span", { class: "tenue proyecto-detalle" }, detalleSistemas(p)) : null),
      i.etiquetas.length || suyos.length ? h("div", { class: "chips" },
        i.etiquetas.map((t) => s.chipEtiqueta(t, () => s.etiquetar([p.ruta], t, false))),
        suyos.map((n) => h("span", { class: "insignia acento", title: "Grupo: se actualiza y verifica con otros proyectos" }, icono("conexiones"), n))) : null,
      p.error ? h("div", { class: "tenue", texto: `No se pudo leer del todo: ${p.error}` }) : null,
      h("div", { class: "acciones" }, p.existe ? boton("Abrir", abrir, { clase: "primario pequeno" })
        : boton("Quitar de la lista", () => s.quitar(p), { clase: "pequeno" })));
    if (p.existe) el.addEventListener("dblclick", (e) => { if (!e.target.closest("button")) abrir(); });
    s.arrastrable(el, "proyecto", p.ruta);
    s.soltable(el, (a) => (a.tipo === "proyecto" && a.valor !== p.ruta) || (a.tipo === "etiqueta" && !i.etiquetas.includes(a.valor)),
      (a) => (a.tipo === "etiqueta" ? s.etiquetar([p.ruta], a.valor)
        : s.mover([a.valor], s.carpetaDe(p), s.pref.orden === "manual" ? p.ruta : null)));
    return el;
  }
  s.tarjeta = tarjeta;

function seccion(c, ps) {
    const clave = c?.id || SIN_CARPETA;
    const plegada = s.pref.plegadas.includes(clave) && !s.filtrando();
    const plegar = () => {
      s.pref.plegadas = plegada ? s.pref.plegadas.filter((x) => x !== clave) : [...s.pref.plegadas, clave];
      guardarPreferencias(s.pref);
      s.pintar();
    };
    const cuerpo = ps.length ? h("div", { class: "rejilla" }, ps.map(s.tarjeta))
      : h("div", { class: "soltar-aqui", texto: s.filtrando() ? "Ningún proyecto de esta carpeta coincide." : "Carpeta vacía: arrastra proyectos aquí." });
    const cab = h("div", { class: "carpeta-cabeza" },
      c ? h("span", { class: "asa", title: "Arrastra para ordenar las carpetas", "aria-hidden": "true" }, icono("asa")) : null,
      h("button", { type: "button", class: "carpeta-plegar", "aria-expanded": String(!plegada), onclick: plegar },
        h("span", { class: `chevron ${plegada ? "plegado" : ""}` }, icono("abajo")),
        h("span", { class: `punto grande color-${c?.color || "gris"}` }),
        h("span", { class: "carpeta-nombre", texto: c ? c.nombre : "Sin carpeta" }),
        h("span", { class: "contador", texto: String(ps.length) })),
      c ? botonIcono("puntos", `Opciones de la carpeta ${c.nombre}`, (b) => menu(b, s.opcionesCarpeta(c, ps))) : null);
    const el = h("section", { class: `carpeta color-${c?.color || "gris"} ${c ? "" : "sin-carpeta"}`, "aria-label": c ? `Carpeta ${c.nombre}` : "Sin carpeta" },
      cab, plegada ? null : cuerpo);
    if (c) s.arrastrable(cab, "carpeta", c.id);
    s.soltable(el, (a) => a.tipo === "proyecto" || (a.tipo === "carpeta" && c && a.valor !== c.id), (a) => {
      if (a.tipo === "proyecto") return s.mover([a.valor], c?.id || null);
      const ids = s.org.carpetas.map((x) => x.id).filter((x) => x !== a.valor);
      ids.splice(ids.indexOf(c.id), 0, a.valor);
      return s.cambiar("/api/organizacion/carpetas/ordenar", { ids });
    });
    return el;
  }
  s.seccion = seccion;

const filtrando = () => Boolean(s.filtros.texto || s.filtros.etiquetas.size || s.filtros.estado !== "todos");
  s.filtrando = filtrando;
}
