/** mis-sistemas.arbol */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

import * as _pre from "./mis-sistemas.pasos.js";
import { PREFERENCIAS, RAIZ, TODOS, PAPELERA, sinTildes, slugDe, porTitulo, leerPreferencias, guardarPreferencias, botonIcono, eliminarSistemas } from "./mis-sistemas.pasos.js";

export function instalar_arbol(s) {
  const _p = _pre;

const carpeta = (id) => s.datos.carpetas.find((c) => c.id === id);
  s.carpeta = carpeta;

const hijas = (padre) => s.datos.carpetas.filter((c) => (c.padre || null) === padre);
  s.hijas = hijas;

const ruta = (id) => {
    const partes = [];
    for (let c = s.carpeta(id); c; c = s.carpeta(c.padre)) partes.unshift(c.nombre);
    return partes;
  };
  s.ruta = ruta;

const ancestros = (id) => {
    const salida = [];
    for (let c = s.carpeta(id); c; c = s.carpeta(c.padre)) salida.unshift(c);
    return salida;
  };
  s.ancestros = ancestros;

const descendientes = (id) => {
    const salida = new Set();
    const pendientes = [id];
    while (pendientes.length) for (const c of s.hijas(pendientes.pop())) if (!salida.has(c.id)) { salida.add(c.id); pendientes.push(c.id); }
    return salida;
  };
  s.descendientes = descendientes;

const instaladoEn = (id) => {
    const lista = s.proyectos.filter((p) => p.existe && (p.sistemas || []).includes(id)).map((p) => p.nombre);
    return lista.length ? lista : (s.datos.sistemas.find((s) => s.id === id)?.instalado || []);
  };
  s.instaladoEn = instaladoEn;

const nombreCarpeta = (id) => (id ? `«${s.ruta(id).join(" / ")}»` : "«Sin carpeta»");
  s.nombreCarpeta = nombreCarpeta;

async function recargar(nuevos) {
    datos = nuevos && nuevos.sistemas ? nuevos : await obtener("/api/mis-sistemas");
    if (s.actual !== TODOS && s.actual !== RAIZ && s.actual !== PAPELERA && !s.carpeta(s.actual)) actual = TODOS;
    for (const id of [...s.elegidos]) if (!s.datos.sistemas.some((s) => s.id === id)) s.elegidos.delete(id);
    s.pintar();
  }
  s.recargar = recargar;

const cambiar = async (rutaApi, cuerpo, aviso) => {
    await enviar(rutaApi, cuerpo);
    await s.recargar();
    if (aviso) avisar(aviso);
  };
  s.cambiar = cambiar;

const mover = (ids, destino, antes = null) => {
    const cambia = ids.some((id) => (s.datos.sistemas.find((s) => s.id === id)?.carpeta || null) !== (destino || null));
    return s.cambiar("/api/mis-sistemas/mover", { ids, carpeta: destino || null, antes },
      cambia ? `${ids.length === 1 ? ids[0] : `${ids.length} sistemas`} → ${s.nombreCarpeta(destino)}` : "");
  };
  s.mover = mover;

const moverCarpeta = (id, padre) => s.cambiar("/api/mis-sistemas/carpeta", { accion: "mover", id, padre: padre || null },
    `Carpeta movida a ${padre ? s.nombreCarpeta(padre) : "la raíz"}`);
  s.moverCarpeta = moverCarpeta;

function arrastrable(el, tipo, valor) {
    el.draggable = true;
    el.addEventListener("dragstart", (e) => {
      e.stopPropagation();
      arrastre = { tipo, valor: tipo === "sistema" && s.elegidos.has(valor) && s.elegidos.size > 1 ? [...s.elegidos] : valor };
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(valor));
      el.classList.add("arrastrando");
      s.zona.classList.add(`arrastrando-${tipo}`);
    });
    el.addEventListener("dragend", () => {
      arrastre = null;
      el.classList.remove("arrastrando");
      s.zona.classList.remove("arrastrando-sistema", "arrastrando-carpeta");
      for (const d of document.querySelectorAll(".destino")) d.classList.remove("destino");
    });
  }
  s.arrastrable = arrastrable;

function soltable(el, acepta, alSoltar) {
    el.addEventListener("dragover", (e) => {
      if (!s.arrastre || !acepta(s.arrastre)) return;
      e.preventDefault();
      e.stopPropagation();
      e.dataTransfer.dropEffect = "move";
      for (const d of document.querySelectorAll(".destino")) if (d !== el) d.classList.remove("destino");
      el.classList.add("destino");
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("destino"); });
    el.addEventListener("drop", (e) => {
      if (!s.arrastre || !acepta(s.arrastre)) return;
      e.preventDefault();
      e.stopPropagation();
      el.classList.remove("destino");
      const a = s.arrastre;
      arrastre = null;
      Promise.resolve(alSoltar(a)).catch((err) => avisar(err.message || String(err), "mal"));
    });
  }
  s.soltable = soltable;

const idsDe = (a) => (Array.isArray(a.valor) ? a.valor : [a.valor]);
  s.idsDe = idsDe;

const aceptaEnCarpeta = (destino) => (a) => (a.tipo === "sistema")
    || (a.tipo === "carpeta" && a.valor !== destino && !s.descendientes(a.valor).has(destino) && (s.carpeta(a.valor)?.padre || null) !== destino);
  s.aceptaEnCarpeta = aceptaEnCarpeta;

const soltarEnCarpeta = (destino) => (a) => (a.tipo === "sistema" ? s.mover(s.idsDe(a), destino) : s.moverCarpeta(a.valor, destino));
  s.soltarEnCarpeta = soltarEnCarpeta;

function opcionesDestino(seleccionado, excluir = new Set()) {
    const opciones = [h("option", { value: "", texto: "Sin carpeta (raíz)", selected: !seleccionado })];
    const recorrer = (padre, nivel) => {
      for (const c of s.hijas(padre)) {
        if (excluir.has(c.id)) continue;
        opciones.push(h("option", { value: c.id, selected: c.id === seleccionado, texto: `${"\u00a0\u00a0".repeat(nivel)}${c.nombre}` }));
        recorrer(c.id, nivel + 1);
      }
    };
    recorrer(null, 1);
    return opciones;
  }
  s.opcionesDestino = opcionesDestino;

async function nuevaCarpeta(padre = null) {
    const nombre = h("input", { type: "text", maxlength: "40", placeholder: "Por ejemplo: Pruebas, Clientes, Archivados", "aria-label": "Nombre de la carpeta" });
    const dentro = h("select", { "aria-label": "Dentro de" }, s.opcionesDestino(padre));
    const id = await dialogo({ titulo: "Nueva carpeta", contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "Las carpetas solo ordenan esta vista: no mueven nada en tu disco ni cambian ningún sistema." }),
      h("label", { class: "campo" }, "Nombre", nombre), h("label", { class: "campo" }, "Dentro de", dentro)),
    acciones: [{ texto: "Crear carpeta", clase: "primario", accion: async () => {
      if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
      const org = await enviar("/api/mis-sistemas/carpeta", { accion: "crear", nombre: nombre.value, padre: dentro.value || null });
      const nueva = org.carpetas.find((c) => (c.padre || null) === (dentro.value || null) && c.nombre.toLowerCase() === nombre.value.trim().replace(/\s+/g, " ").toLowerCase());
      return nueva?.id || true;
    } }] });
    if (id) { await s.recargar(); avisar("Carpeta creada"); }
    return id;
  }
  s.nuevaCarpeta = nuevaCarpeta;

async function renombrarCarpeta(c) {
    const nombre = h("input", { type: "text", maxlength: "40", value: c.nombre, "aria-label": "Nombre de la carpeta" });
    const ok = await dialogo({ titulo: `Cambiar el nombre de «${c.nombre}»`, contenido: h("label", { class: "campo" }, "Nombre", nombre),
      acciones: [{ texto: "Guardar", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        await enviar("/api/mis-sistemas/carpeta", { accion: "renombrar", id: c.id, nombre: nombre.value });
        return true;
      } }] });
    if (ok) await s.recargar();
  }
  s.renombrarCarpeta = renombrarCarpeta;

async function moverCarpetaDialogo(c) {
    const dentro = h("select", { "aria-label": "Mover dentro de" }, s.opcionesDestino(c.padre, new Set([c.id, ...s.descendientes(c.id)])));
    const destino = await dialogo({ titulo: `Mover la carpeta «${c.nombre}»`, contenido: h("label", { class: "campo" }, "Dentro de", dentro),
      acciones: [{ texto: "Mover", clase: "primario", accion: () => ({ padre: dentro.value || null }) }] });
    if (destino) await s.moverCarpeta(c.id, destino.padre);
  }
  s.moverCarpetaDialogo = moverCarpetaDialogo;

async function borrarCarpeta(c) {
    const subcarpetas = s.descendientes(c.id);
    const todas = new Set([c.id, ...subcarpetas]);
    const dentro = s.datos.sistemas.filter((s) => todas.has(s.carpeta));
    if (dentro.length || subcarpetas.size) {
      const ok = await confirmar({ titulo: `¿Borrar la carpeta «${c.nombre}»?`, peligro: true, si: "Borrar la carpeta",
        texto: `Tiene ${dentro.length} sistema(s)${subcarpetas.size ? ` y ${subcarpetas.size} subcarpeta(s)` : ""}. Los sistemas pasan a «Sin carpeta»: no se borra ninguno.` });
      if (!ok) return;
    }
    await s.cambiar("/api/mis-sistemas/carpeta", { accion: "borrar", id: c.id, confirmar: true }, `Carpeta «${c.nombre}» borrada`);
  }
  s.borrarCarpeta = borrarCarpeta;

async function moverDialogo(ids) {
    const una = ids.length === 1 ? s.datos.sistemas.find((s) => s.id === ids[0]) : null;
    const dentro = h("select", { "aria-label": "Mover a" }, s.opcionesDestino(una?.carpeta || null));
    const nueva = h("input", { type: "text", maxlength: "40", placeholder: "Nombre de la carpeta nueva (opcional)", "aria-label": "O crea una carpeta nueva" });
    const destino = await dialogo({ titulo: una ? `Mover «${una.titulo}»` : `Mover ${ids.length} sistemas`,
      contenido: h("div", { class: "pila" }, h("label", { class: "campo" }, "Carpeta", dentro),
        h("label", { class: "campo" }, "O crea una carpeta nueva (dentro de la elegida)", nueva)),
      acciones: [{ texto: "Mover", clase: "primario", accion: async () => {
        if (!nueva.value.trim()) return { carpeta: dentro.value || null };
        const org = await enviar("/api/mis-sistemas/carpeta", { accion: "crear", nombre: nueva.value, padre: dentro.value || null });
        const nombre = nueva.value.trim().replace(/\s+/g, " ").toLowerCase();
        return { carpeta: org.carpetas.find((c) => (c.padre || null) === (dentro.value || null) && c.nombre.toLowerCase() === nombre)?.id || null };
      } }] });
    if (destino) await s.mover(ids, destino.carpeta);
  }
  s.moverDialogo = moverDialogo;
}
