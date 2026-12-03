// Filas de proyecto y secciones por carpeta.

import { h, boton, icono, menu } from "../ui.js";
import { MODOS } from "../flujo.js";
import { estadoProyecto, monograma } from "./proyectos.tarjeta.js";
import { claseColor, estiloColor } from "./proyectos.colores.js";

const SIN_CARPETA = "_sin";

export function crearOrganizadorProyectos(ctx) {
  const {
    ir, org, pref, filtrando, carpetaDe, mover, cambiar,
    arrastrable, soltable, agentesDe, tituloSistema,
    opcionesProyecto, opcionesCarpeta, botonIcono, quitar,
  } = ctx;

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
      ctx.guardarPreferencias(pref);
      ctx.pintar();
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

  return { tarjeta, seccion };
}