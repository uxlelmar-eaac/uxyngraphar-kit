/** proyectos.organizacion */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, elegirVarios, pedirDatos, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

import * as _pre from "./proyectos.pasos.js";
import { COLORES, SIN_CARPETA, PREFERENCIAS, ORG_VACIA, estadoProyecto, detalleSistemas, tarjetaProyecto, atencion, gravedad, porNombre, aSlug, leerPreferencias, guardarPreferencias, selectorColor, botonIcono } from "./proyectos.pasos.js";

export function instalar_organizacion(s) {
  const _p = _pre;

const agregar = async () => { if ((await agregarProyectos()).length) s.recargar(); };
  s.agregar = agregar;

const info = (p) => s.org.proyectos[p.ruta] || { carpeta: null, etiquetas: [] };
  s.info = info;

const carpetaDe = (p) => (s.org.carpetas.some((c) => c.id === s.info(p).carpeta) ? s.info(p).carpeta : null);
  s.carpetaDe = carpetaDe;

const colorEtiqueta = (nombre) => s.org.etiquetas.find((e) => e.nombre === nombre)?.color || "gris";
  s.colorEtiqueta = colorEtiqueta;

const gruposDe = (p) => Object.keys(s.grupos).filter((n) => s.grupos[n].includes(p.ruta));
  s.gruposDe = gruposDe;

async function cambiar(ruta, datos, aviso) {
    org = await enviar(ruta, datos);
    s.pintar();
    if (aviso) avisar(aviso);
  }
  s.cambiar = cambiar;

const mover = (rutas, carpeta, antes) => {
    const destino = s.org.carpetas.find((c) => c.id === carpeta);
    const cambia = rutas.some((r) => (s.info({ ruta: r }).carpeta || null) !== (carpeta || null));
    return s.cambiar("/api/organizacion/mover", { rutas, carpeta: carpeta || null, antes: antes || null },
      cambia ? (destino ? `Movido a «${destino.nombre}»` : "Movido a «Sin carpeta»") : "");
  };
  s.mover = mover;

const etiquetar = (rutas, etiqueta, poner = true) => s.cambiar("/api/organizacion/etiquetar", { rutas, etiqueta, poner },
    poner ? `Etiqueta «${etiqueta}» puesta` : "");
  s.etiquetar = etiquetar;

function arrastrable(el, tipo, valor) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      arrastre = { tipo, valor };
      e.dataTransfer.effectAllowed = tipo === "etiqueta" ? "copy" : "move";
      e.dataTransfer.setData("text/plain", String(valor));
      el.classList.add("arrastrando");
      s.zona.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      arrastre = null;
      el.classList.remove("arrastrando");
      s.zona.classList.remove("arrastrando-proyecto", "arrastrando-etiqueta", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  s.arrastrable = arrastrable;

function soltable(el, acepta, alSoltar) {
    const sobreSiMismo = (e) => s.arrastre?.tipo === "proyecto" && e.target.closest?.(".proyecto.arrastrando");
    el.addEventListener("dragover", (e) => {
      if (!s.arrastre || !acepta(s.arrastre) || sobreSiMismo(e)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = s.arrastre.tipo === "etiqueta" ? "copy" : "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!s.arrastre || !acepta(s.arrastre) || sobreSiMismo(e)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = s.arrastre;
      arrastre = null;
      Promise.resolve(alSoltar(a)).catch((err) => avisar(err.message || String(err), "mal"));
    });
  }
  s.soltable = soltable;

function editarCarpeta(c) {
    const nombre = h("input", { type: "text", value: c?.nombre || "", placeholder: "Por ejemplo: Clientes, Personales, Archivados", "aria-label": "Nombre de la carpeta" });
    const color = selectorColor(c?.color || "oro");
    return dialogo({ titulo: c ? `Editar la carpeta «${c.nombre}»` : "Nueva carpeta",
      contenido: h("div", { class: "pila" },
        h("p", { class: "tenue", texto: "Las carpetas solo ordenan esta lista: no mueven ni cambian nada en tu disco." }),
        h("label", { class: "campo" }, "Nombre", nombre), h("div", { class: "pila" }, h("b", { texto: "Color" }), color.nodo)),
      acciones: [{ texto: c ? "Guardar" : "Crear carpeta", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        await s.cambiar("/api/organizacion/carpeta", c ? { accion: "cambiar", id: c.id, nombre: nombre.value, color: color.valor() }
          : { accion: "crear", nombre: nombre.value, color: color.valor() });
        return s.org.carpetas.find((x) => x.nombre.toLowerCase() === nombre.value.trim().toLowerCase())?.id || true;
      } }] });
  }
  s.editarCarpeta = editarCarpeta;

function editarEtiquetaNueva(rutas = []) {
    const nombre = h("input", { type: "text", placeholder: "Por ejemplo: urgente, cliente, pausado", "aria-label": "Nombre de la etiqueta" });
    const color = selectorColor(COLORES[s.org.etiquetas.length % COLORES.length][0]);
    return dialogo({ titulo: "Nueva etiqueta", contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "Un proyecto puede tener varias etiquetas. Después arrástrala sobre un proyecto para ponérsela." }),
      h("label", { class: "campo" }, "Nombre", nombre), h("div", { class: "pila" }, h("b", { texto: "Color" }), color.nodo)),
    acciones: [{ texto: "Crear etiqueta", clase: "primario", accion: async () => {
      if (!nombre.value.trim()) { avisar("Escribe un nombre para la etiqueta", "mal"); return false; }
      await s.cambiar("/api/organizacion/etiqueta", { accion: "crear", nombre: nombre.value, color: color.valor() });
      if (rutas.length) await s.etiquetar(rutas, nombre.value.trim());
      return true;
    } }] });
  }
  s.editarEtiquetaNueva = editarEtiquetaNueva;

function gestionarEtiquetas() {
    const filas = s.org.etiquetas.map((e) => ({ e, nombre: h("input", { type: "text", value: e.nombre, "aria-label": `Nombre de ${e.nombre}` }),
      color: h("select", { "aria-label": `Color de ${e.nombre}` }, COLORES.map(([v, t]) => h("option", { value: v, selected: v === e.color, texto: t }))),
      borrar: h("input", { type: "checkbox", "aria-label": `Borrar ${e.nombre}` }) }));
    const usos = (n) => Object.values(s.org.proyectos).filter((p) => p.etiquetas.includes(n)).length;
    return dialogo({ titulo: "Etiquetas", contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "Cambia el nombre o el color. Borrar una etiqueta la quita de todos los proyectos; los proyectos no se tocan." }),
      h("ul", { class: "lista desplazable" }, filas.map((f) => h("li", { class: "fila-etiqueta" },
        h("span", { class: `punto color-${f.e.color}` }), f.nombre, f.color,
        h("span", { class: "tenue", texto: `${usos(f.e.nombre)} proy.` }),
        h("label", { class: "casilla" }, f.borrar, h("span", { texto: "Borrar" })))))),
    acciones: [{ texto: "Guardar cambios", clase: "primario", accion: async () => {
      for (const f of filas) {
        if (f.borrar.checked) await s.cambiar("/api/organizacion/etiqueta", { accion: "borrar", nombre: f.e.nombre });
        else if (f.nombre.value.trim() !== f.e.nombre || f.color.value !== f.e.color) {
          await s.cambiar("/api/organizacion/etiqueta", { accion: "cambiar", nombre: f.e.nombre, nuevo: f.nombre.value, color: f.color.value });
        }
      }
      avisar("Etiquetas guardadas");
      return true;
    } }] });
  }
  s.gestionarEtiquetas = gestionarEtiquetas;

function editarEtiquetasDe(p) {
    const actuales = s.info(p).etiquetas;
    const casillas = s.org.etiquetas.map((e) => h("input", { type: "checkbox", value: e.nombre, checked: actuales.includes(e.nombre) }));
    const nueva = h("input", { type: "text", placeholder: "Nueva etiqueta (opcional)", "aria-label": "Nueva etiqueta" });
    return dialogo({ titulo: `Etiquetas de ${p.nombre}`, contenido: h("div", { class: "pila" },
      s.org.etiquetas.length ? h("div", { class: "chips elegir-etiquetas" }, s.org.etiquetas.map((e, i) =>
        h("label", { class: `chip color-${e.color}` }, casillas[i], h("span", { class: "punto" }), e.nombre)))
        : h("p", { class: "tenue", texto: "Aún no tienes etiquetas: escribe una abajo para crearla." }),
      h("label", { class: "campo" }, "Crear y poner otra", nueva)),
    acciones: [{ texto: "Guardar", clase: "primario", accion: async () => {
      const elegidas = casillas.filter((c) => c.checked).map((c) => c.value);
      if (nueva.value.trim()) elegidas.push(nueva.value.trim());
      await s.cambiar("/api/organizacion/etiquetas", { ruta: p.ruta, etiquetas: elegidas }, "Etiquetas guardadas");
      return true;
    } }] });
  }
  s.editarEtiquetasDe = editarEtiquetasDe;
}
