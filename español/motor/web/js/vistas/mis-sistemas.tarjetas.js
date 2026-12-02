/** mis-sistemas.tarjetas */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

import * as _pre from "./mis-sistemas.pasos.js";
import { PREFERENCIAS, RAIZ, TODOS, PAPELERA, sinTildes, slugDe, porTitulo, leerPreferencias, guardarPreferencias, botonIcono, eliminarSistemas } from "./mis-sistemas.pasos.js";

export function instalar_tarjetas(s) {
  const _p = _pre;

function nodo({ id, nombre, icon, contador, soltar, extra, nivel = 0, carpetaObj = null, plegable = false }) {
    const plegada = carpetaObj && s.pref.plegadas.includes(carpetaObj.id);
    const fila = h("div", { class: `nodo-carpeta ${s.actual === id ? "activo" : ""}`, style: `--nivel:${nivel}`, "data-carpeta": id },
      plegable ? h("button", { type: "button", class: "nodo-plegar", "aria-label": plegada ? `Abrir ${nombre}` : `Plegar ${nombre}`, "aria-expanded": String(!plegada),
        onclick: () => { s.pref.plegadas = plegada ? s.pref.plegadas.filter((x) => x !== carpetaObj.id) : [...s.pref.plegadas, carpetaObj.id]; guardarPreferencias(s.pref); s.pintar(); } },
      h("span", { class: `chevron ${plegada ? "plegado" : ""}` }, icono("abajo"))) : h("span", { class: "nodo-hueco" }),
      h("button", { type: "button", class: "nodo-ir", "aria-current": s.actual === id ? "true" : null, onclick: () => s.elegir(id) },
        icono(icon), h("span", { class: "nodo-nombre", texto: nombre }), contador !== undefined ? h("span", { class: "contador", texto: String(contador) }) : null),
      extra || null);
    if (soltar) s.soltable(fila, soltar.acepta, soltar.alSoltar);
    if (carpetaObj) s.arrastrable(fila, "carpeta", carpetaObj.id);
    return fila;
  }
  s.nodo = nodo;

function pintarArbol() {
    const filas = [
      s.nodo({ id: TODOS, nombre: "Todos", icon: "lista", contador: s.datos.sistemas.length }),
      s.nodo({ id: RAIZ, nombre: "Sin carpeta", icon: "proyectos", contador: s.cuantos(null), soltar: { acepta: s.aceptaEnCarpeta(null), alSoltar: s.soltarEnCarpeta(null) } }),
    ];
    const recorrer = (padre, nivel) => {
      for (const c of s.hijas(padre)) {
        const tieneHijas = s.hijas(c.id).length > 0;
        filas.push(s.nodo({ id: c.id, nombre: c.nombre, icon: "carpeta", contador: s.cuantos(c.id), nivel, carpetaObj: c, plegable: tieneHijas,
          soltar: { acepta: s.aceptaEnCarpeta(c.id), alSoltar: s.soltarEnCarpeta(c.id) },
          extra: botonIcono("puntos", `Opciones de la carpeta ${c.nombre}`, (b) => menu(b, s.opcionesCarpeta(c))) }));
        if (tieneHijas && !s.pref.plegadas.includes(c.id)) recorrer(c.id, nivel + 1);
      }
    };
    recorrer(null, 1);
    filas.push(h("hr", {}), s.nodo({ id: PAPELERA, nombre: "Papelera", icon: "basura", contador: s.datos.papelera }));
    vaciar(s.arbol, h("div", { class: "arbol-cabeza" }, h("b", { texto: "Carpetas" }),
      botonIcono("mas", "Nueva carpeta", () => s.nuevaCarpeta(s.carpeta(s.actual) ? s.actual : null))), filas);
  }
  s.pintarArbol = pintarArbol;

function elegir(id) {
    actual = id;
    s.pref.carpeta = id;
    guardarPreferencias(s.pref);
    s.elegidos.clear();
    s.pintar();
  }
  s.elegir = elegir;

function estado(s) {
    if (s.estado === "web") return insignia("solo en la web", "acento");
    if (s.estado === "papelera") return insignia("en la papelera", "mal");
    if (s.errores.length) return insignia(`${s.errores.length} pendiente(s) de validar`, "aviso");
    return insignia("valida", "bien");
  }
  s.estado = estado;

function tarjeta(s, enOrdenManual) {
    const donde = s.instaladoEn(s.id);
    const marca = h("input", { type: "checkbox", checked: s.elegidos.has(s.id), "aria-label": `Elegir ${s.titulo}` });
    marca.addEventListener("change", () => { if (marca.checked) s.elegidos.add(s.id); else s.elegidos.delete(s.id); s.pintarSeleccion(); el.classList.toggle("elegido", marca.checked); });
    const el = h("article", { class: `tarjeta tarjeta-item sistema-mio ${s.elegidos.has(s.id) ? "elegido" : ""}`, "data-id": s.id },
      h("div", { class: "proyecto-cabeza" },
        h("label", { class: "elegir-sistema" }, marca),
        h("span", { class: "asa", title: "Arrastra a una carpeta o entre sistemas para ordenar", "aria-hidden": "true" }, icono("asa")),
        h("div", { class: "proyecto-titulo" }, h("h3", { texto: s.titulo }), h("code", { class: "tenue", texto: s.id })),
        botonIcono("puntos", `Opciones de ${s.titulo}`, (b) => menu(b, s.opcionesSistema(s)))),
      h("div", { class: "proyecto-estado" }, s.estado(s),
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
        s.actual === TODOS || s.filtros.texto ? h("span", {}, icono("carpeta"), s.carpeta ? s.ruta(s.carpeta).join(" / ") : "Sin carpeta") : null,
        donde.length ? h("span", { title: donde.join(", ") }, icono("proyectos"), `Instalado en ${donde.length} proyecto(s)`) : null),
      h("div", { class: "acciones" },
        s.accionPrincipal(s),
        s.estado === "local" ? boton("Revisar archivos", () => s.ir("revision", { id: s.id }), { clase: "pequeno", icono: "lista", titulo: "A pantalla completa: lee sus archivos, mejora fragmentos con IA y deja notas y resaltados" }) : null,
        boton("Mover a…", () => s.moverDialogo([s.id]), { clase: "pequeno", icono: "carpeta" })));
    el.dataset.estado = s.estado || "local";
    el.addEventListener("dblclick", (e) => { if (!e.target.closest("button, input, label")) s.ir("creador", { id: s.id }); });
    s.arrastrable(el, "sistema", s.id);
    if (enOrdenManual) {
      s.soltable(el, (a) => a.tipo === "sistema" && !s.idsDe(a).includes(s.id), (a) => s.mover(s.idsDe(a), s.carpeta || null, s.id));
    }
    return el;
  }
  s.tarjeta = tarjeta;

function pintarSeleccion() {
    s.barraSeleccion.hidden = !s.elegidos.size;
    if (!s.elegidos.size) return;
    vaciar(s.barraSeleccion, h("b", { texto: `${s.elegidos.size} elegido(s)` }),
      boton("Mover a…", () => s.moverDialogo([...s.elegidos]), { clase: "pequeno", icono: "carpeta" }),
      boton("Archivar", () => s.archivar([...s.elegidos], true), { clase: "pequeno", icono: "lista", titulo: "Ocultarlos del Taller sin borrar nada" }),
      boton("Eliminar…", () => s.eliminar([...s.elegidos]), { clase: "pequeno peligro", icono: "basura" }),
      boton("Quitar la selección", () => { s.elegidos.clear(); s.pintar(); }, { clase: "fantasma pequeno" }));
  }
  s.pintarSeleccion = pintarSeleccion;

const pasa = (s) => (!s.filtros.familia || s.familia === s.filtros.familia)
    && (!s.filtros.archivo
      || (s.filtros.archivo === "archivados" && s.archivado)
      || (s.filtros.archivo === "taller" && !s.archivado && s.estado !== "papelera")
      || (["local", "web", "papelera"].includes(s.filtros.archivo) && s.estado === s.filtros.archivo))
    && (!s.filtros.texto || `${s.titulo} ${sinTildes(s.titulo)} ${s.id} ${s.descripcion}`.toLowerCase().includes(s.filtros.texto));
  s.pasa = pasa;

function ordenar(lista) {
    if (s.pref.orden === "titulo") return [...lista].sort(porTitulo);
    if (s.pref.orden === "estado") return [...lista].sort((a, b) => b.errores.length - a.errores.length || porTitulo(a, b));
    if (s.pref.orden === "familia") return [...lista].sort((a, b) => a.familia.localeCompare(b.familia) || porTitulo(a, b));
    return lista;   // el servidor ya los da en tu orden
  }
  s.ordenar = ordenar;
}
