// Árbol de carpetas en Mis sistemas.

import { h, vaciar, icono, menu } from "../ui.js";
import { RAIZ, TODOS, PAPELERA, botonIcono, guardarPreferencias } from "./mis-sistemas.prefs.js";
import { opcionesCarpeta } from "./mis-sistemas.acciones.js";

export function crearArbolMisSistemas(ctx) {
  const {
    datos, pref, getActual, setActual, elegidos, pintar,
    hijas, cuantos, soltable, arrastrable, aceptaEnCarpeta, soltarEnCarpeta,
    dialogos, carpeta,
  } = ctx;

  const arbol = h("nav", { class: "arbol-carpetas", "aria-label": "Carpetas de Sistemas" });

  function nodo({ id, nombre, icon, contador, soltar, extra, nivel = 0, carpetaObj = null, plegable = false }) {
    const plegada = carpetaObj && pref.plegadas.includes(carpetaObj.id);
    const fila = h("div", { class: `nodo-carpeta ${getActual() === id ? "activo" : ""}`, style: `--nivel:${nivel}`, "data-carpeta": id },
      plegable ? h("button", { type: "button", class: "nodo-plegar", "aria-label": plegada ? `Abrir ${nombre}` : `Plegar ${nombre}`, "aria-expanded": String(!plegada),
        onclick: () => { pref.plegadas = plegada ? pref.plegadas.filter((x) => x !== carpetaObj.id) : [...pref.plegadas, carpetaObj.id]; guardarPreferencias(pref); pintar(); } },
        h("span", { class: `chevron ${plegada ? "plegado" : ""}` }, icono("abajo"))) : h("span", { class: "nodo-hueco" }),
      h("button", { type: "button", class: "nodo-ir", "aria-current": getActual() === id ? "true" : null, onclick: () => elegir(id) },
        icono(icon), h("span", { class: "nodo-nombre", texto: nombre }), contador !== undefined ? h("span", { class: "contador", texto: String(contador) }) : null),
      extra || null);
    if (soltar) soltable(fila, soltar.acepta, soltar.alSoltar);
    if (carpetaObj) arrastrable(fila, "carpeta", carpetaObj.id);
    return fila;
  }

  function elegir(id) {
    setActual(id);
    pref.carpeta = id;
    guardarPreferencias(pref);
    elegidos.clear();
    pintar();
  }

  function pintarArbol() {
    const filas = [
      nodo({ id: TODOS, nombre: "Todos", icon: "lista", contador: datos.sistemas.length }),
      nodo({ id: RAIZ, nombre: "Sin carpeta", icon: "proyectos", contador: cuantos(null), soltar: { acepta: aceptaEnCarpeta(null), alSoltar: soltarEnCarpeta(null) } }),
    ];
    const recorrer = (padre, nivel) => {
      for (const c of hijas(padre)) {
        const tieneHijas = hijas(c.id).length > 0;
        filas.push(nodo({ id: c.id, nombre: c.nombre, icon: "carpeta", contador: cuantos(c.id), nivel, carpetaObj: c, plegable: tieneHijas,
          soltar: { acepta: aceptaEnCarpeta(c.id), alSoltar: soltarEnCarpeta(c.id) },
          extra: botonIcono("puntos", `Opciones de la carpeta ${c.nombre}`, (b) => menu(b, opcionesCarpeta(dialogos, c))) }));
        if (tieneHijas && !pref.plegadas.includes(c.id)) recorrer(c.id, nivel + 1);
      }
    };
    recorrer(null, 1);
    filas.push(h("hr", {}), nodo({ id: PAPELERA, nombre: "Papelera", icon: "basura", contador: datos.papelera }));
    const btnOcultar = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono arbol-plegar-btn",
      title: "Ocultar carpetas",
      "aria-label": "Ocultar carpetas",
      onclick: () => alternarArbol(true),
    }, icono("siguiente"));
    vaciar(arbol, h("div", { class: "arbol-cabeza" },
      h("b", { texto: "Carpetas" }),
      h("div", { class: "arbol-cabeza-acciones" },
        botonIcono("mas", "Nueva carpeta", () => dialogos.nuevaCarpeta(carpeta(getActual()) ? getActual() : null)),
        btnOcultar)), filas);
  }

  let alternarArbol = () => {};

  return { arbol, pintarArbol, elegir, bindAlternarArbol: (fn) => { alternarArbol = fn; } };
}