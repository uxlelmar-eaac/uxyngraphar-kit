// Tarjeta de un sistema en el catálogo.

import { h, boton, insignia, icono, menu } from "../ui.js";
import { FAMILIAS } from "./creador-editor.js";
import { TODOS, botonIcono } from "./mis-sistemas.prefs.js";

export function crearTarjetaSistema(ctx) {
  const {
    getActual, filtros, ruta, instaladoEn, elegidos, pintarSeleccion, arrastrable, soltable, idsDe,
    mover, moverDialogo, accionPrincipal, opcionesSistema, ir, traer, editarEnEditor, avisar,
  } = ctx;

  function estado(s) {
    if (s.estado === "web") return insignia("solo en la web", "acento");
    if (s.estado === "papelera") return insignia("en la papelera", "mal");
    if (s.errores.length) return insignia(`${s.errores.length} pendiente(s) de validar`, "aviso");
    return insignia("valida", "bien");
  }

  function tarjeta(s, enOrdenManual) {
    const donde = instaladoEn(s.id);
    const marca = h("input", { type: "checkbox", checked: elegidos.has(s.id), "aria-label": `Elegir ${s.titulo}` });
    marca.addEventListener("change", () => { if (marca.checked) elegidos.add(s.id); else elegidos.delete(s.id); pintarSeleccion(); el.classList.toggle("elegido", marca.checked); });
    const el = h("article", { class: `tarjeta tarjeta-item sistema-mio ${elegidos.has(s.id) ? "elegido" : ""}`, "data-id": s.id },
      h("div", { class: "proyecto-cabeza" },
        h("label", { class: "elegir-sistema" }, marca),
        h("span", { class: "asa", title: "Arrastra a una carpeta o entre sistemas para ordenar", "aria-hidden": "true" }, icono("asa")),
        h("div", { class: "proyecto-titulo" }, h("h3", { texto: s.titulo }), h("code", { class: "tenue", texto: s.id })),
        botonIcono("puntos", `Opciones de ${s.titulo}`, (b) => menu(b, opcionesSistema(s)))),
      h("div", { class: "proyecto-estado" }, estado(s),
        s.estado === "local" ? insignia("local", "bien") : null,
        s.web && s.estado !== "web" ? insignia("web", "acento") : null,
        s.publicado ? insignia("mercado", "acento") : null,
        s.estado === "local" && s.implementado === true ? insignia("Implementado ✓", "bien") : null,
        s.estado === "local" && s.implementado === false && !s.errores.length ? insignia("esqueleto: falta contenido", "aviso") : null,
        s.archivado ? insignia("archivado", "nota") : null,
        s.familia ? insignia(FAMILIAS[s.familia] || s.familia) : null,
        s.version ? h("span", { class: "tenue", texto: `v${s.version}` }) : null),
      s.descripcion ? h("p", { class: "tenue descripcion-corta", texto: s.descripcion }) : null,
      h("div", { class: "tenue detalle-sistema" },
        getActual() === TODOS || filtros.texto ? h("span", {}, icono("carpeta"), s.carpeta ? ruta(s.carpeta).join(" / ") : "Sin carpeta") : null,
        donde.length ? h("span", { title: donde.join(", ") }, icono("proyectos"), `Instalado en ${donde.length} proyecto(s)`) : null),
      h("div", { class: "acciones" },
        accionPrincipal(s),
        s.estado === "local" ? boton("Revisar", () => ir("editor", { sistema: s.id, vista: "revisar" }), { clase: "pequeno", icono: "lista", titulo: "Abrir en Editor en modo Revisar (notas y resaltados)" }) : null,
        boton("Mover a…", () => moverDialogo([s.id]), { clase: "pequeno", icono: "carpeta" })));
    el.dataset.estado = s.estado || "local";
    el.addEventListener("dblclick", (e) => {
      if (e.target.closest("button, input, label")) return;
      if (s.estado === "local") editarEnEditor(s.id);
      else if (s.estado === "web") traer(s).catch((err) => avisar(err.message, "mal"));
    });
    arrastrable(el, "sistema", s.id);
    if (enOrdenManual) {
      soltable(el, (a) => a.tipo === "sistema" && !idsDe(a).includes(s.id), (a) => mover(idsDe(a), s.carpeta || null, s.id));
    }
    return el;
  }

  return { tarjeta };
}