/** proyectos.pintar */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, dialogo, elegirVarios, pedirDatos, icono, menu } from "../ui.js";
import { agregarProyectos } from "../explorador.js";
import { MODOS } from "../flujo.js";
import { quitarProyecto } from "./quitar-proyecto.js";

import * as _pre from "./proyectos.pasos.js";
import { COLORES, SIN_CARPETA, PREFERENCIAS, ORG_VACIA, estadoProyecto, detalleSistemas, tarjetaProyecto, atencion, gravedad, porNombre, aSlug, leerPreferencias, guardarPreferencias, selectorColor, botonIcono } from "./proyectos.pasos.js";

export function instalar_pintar(s) {
  const _p = _pre;

function pasa(p) {
    const i = s.info(p);
    if (s.filtros.texto && !`${p.nombre} ${p.grupo} ${i.etiquetas.join(" ")} ${s.gruposDe(p).join(" ")}`.toLowerCase().includes(s.filtros.texto)) return false;
    for (const t of s.filtros.etiquetas) if (!i.etiquetas.includes(t)) return false;
    if (s.filtros.estado === "atencion") return atencion(p);
    if (s.filtros.estado === "al-dia") return !atencion(p) && p.sistemas.length > 0;
    if (s.filtros.estado === "sin-sistemas") return p.existe && !p.sistemas.length;
    return true;
  }
  s.pasa = pasa;

function ordenar(ps) {
    if (s.pref.orden === "nombre") return [...ps].sort(porNombre);
    if (s.pref.orden === "estado") return [...ps].sort((a, b) => gravedad(a) - gravedad(b) || porNombre(a, b));
    const pos = new Map(s.org.orden.map((r, i) => [r, i]));
    return [...ps].sort((a, b) => (pos.get(a.ruta) ?? Infinity) - (pos.get(b.ruta) ?? Infinity) || porNombre(a, b));
  }
  s.ordenar = ordenar;

function pintarEtiquetas() {
    const chips = s.org.etiquetas.map((e) => {
      const activa = s.filtros.etiquetas.has(e.nombre);
      // span con rol de botón: Firefox no deja arrastrar un <button>
      const b = h("span", { role: "button", tabindex: "0", class: `chip pulsable color-${e.color}`, "aria-pressed": String(activa),
        title: "Pulsa para filtrar · arrastra sobre un proyecto para ponérsela" }, h("span", { class: "punto" }), e.nombre);
      const alternar = () => {
        if (activa) s.filtros.etiquetas.delete(e.nombre); else s.filtros.etiquetas.add(e.nombre);
        s.pintar();
      };
      b.addEventListener("click", alternar);
      b.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); alternar(); } });
      s.arrastrable(b, "etiqueta", e.nombre);
      return b;
    });
    vaciar(s.barraEtiquetas, h("span", { class: "barra-titulo" }, icono("etiqueta"), "Etiquetas"), ...chips,
      h("button", { type: "button", class: "chip chip-nueva", onclick: () => s.editarEtiquetaNueva() }, icono("mas"), "Nueva etiqueta"),
      s.org.etiquetas.length ? h("button", { type: "button", class: "enlace tenue", onclick: () => s.gestionarEtiquetas(), texto: "Editar etiquetas" }) : null,
      s.org.etiquetas.length ? null : h("span", { class: "tenue", texto: "Ponles etiquetas como «cliente» o «urgente» para encontrarlos rápido." }));
  }
  s.pintarEtiquetas = pintarEtiquetas;

function pintarResumen(visibles) {
    const pendientes = s.lista.filter(atencion).length;
    vaciar(s.resumen,
      h("span", { class: "tenue", texto: s.filtrando() ? `Mostrando ${visibles} de ${lista.length} proyectos` : `${lista.length} proyecto(s)` }),
      pendientes && s.filtros.estado !== "atencion" ? h("button", { type: "button", class: "enlace", texto: `${pendientes} necesita(n) atención`,
        onclick: () => { s.filtros.estado = s.estado.value = "atencion"; s.pintar(); } }) : null,
      s.filtrando() ? h("button", { type: "button", class: "enlace", texto: "Quitar filtros", onclick: () => {
        s.filtros.texto = s.buscar.value = ""; s.filtros.estado = s.estado.value = "todos"; s.filtros.etiquetas.clear(); s.pintar();
      } }) : null,
      s.pref.orden === "manual" && !s.filtrando() ? h("span", { class: "tenue pista", texto: "Arrastra los proyectos entre carpetas o para ordenarlos. Doble clic abre un proyecto." }) : null);
  }
  s.pintarResumen = pintarResumen;

function pintar() {
    s.zona.classList.toggle("vista-lista", s.pref.vista === "lista");
    s.pintarEtiquetas();
    const visibles = s.ordenar(s.lista.filter(s.pasa));
    s.pintarResumen(visibles.length);
    const secciones = s.org.carpetas.map((c) => s.seccion(c, visibles.filter((p) => s.carpetaDe(p) === c.id)))
      .filter((s, i) => !s.filtrando() || visibles.some((p) => s.carpetaDe(p) === s.org.carpetas[i].id));
    const sueltos = visibles.filter((p) => !s.carpetaDe(p));
    if (sueltos.length || (s.org.carpetas.length && !s.filtrando())) secciones.push(s.seccion(null, sueltos));
    vaciar(s.zona, secciones, visibles.length ? null
      : h("div", { class: "vacio" }, h("h3", { texto: "Ningún proyecto coincide" }), h("p", { texto: "Prueba con otra búsqueda o quita los filtros." })));
  }
  s.pintar = pintar;

function pintarGrupos() { vaciar(s.zonaGrupos, s.seccionGrupos()); }
  s.pintarGrupos = pintarGrupos;

function seccionGrupos() {
    const existentes = s.lista.filter((p) => p.existe);
    const nuevo = async () => {
      const datos = await pedirDatos({ titulo: "Nuevo grupo", explicacion: "Por ejemplo «tienda» para su backend, frontend y landing.",
        campos: [{ nombre: "nombre", etiqueta: "Nombre del grupo" }], si: "Siguiente" });
      if (!datos?.nombre) return;
      const eleccion = elegirVarios(existentes.map((p) => ({ valor: p.ruta, titulo: p.nombre, detalle: p.ruta })), []);
      const rutas = await dialogo({ titulo: `Proyectos de «${aSlug(datos.nombre)}»`, contenido: eleccion.nodo,
        acciones: [{ texto: "Crear grupo", clase: "primario", accion: () => {
          const v = eleccion.valores();
          if (v.length < 2) { avisar("Elige al menos dos proyectos", "mal"); return false; }
          return v;
        } }] });
      if (rutas) await s.guardarGrupo(aSlug(datos.nombre), rutas, "Grupo creado");
    };
    const informe = (titulo, filas, texto) => dialogo({ titulo, cancelar: "Cerrar", contenido: h("ul", { class: "lista" },
      filas.map((f) => h("li", {}, insignia(f.error || f.codigo ? "revisar" : "bien", f.error || f.codigo ? "mal" : "bien"),
        h("span", { texto: `${f.nombre}: ${f.error || texto(f)}` })))) });
    const tarjetaGrupo = (nombre) => {
      const miembros = s.grupos[nombre];
      const tabla = h("div", { class: "desplazable" });
      const verMatriz = async () => {
        if (tabla.childNodes.length) { tabla.replaceChildren(); return; }
        const m = await obtener("/api/grupos/matriz", { nombre });
        tabla.replaceChildren(h("table", { class: "matriz" },
          h("thead", {}, h("tr", {}, h("th", { texto: "Sistema" }), ...m.repos.map((r) => h("th", { texto: r.nombre })))),
          h("tbody", {}, ...m.sistemas.map((pid) => h("tr", {}, h("td", { texto: pid }), ...m.repos.map((r) => {
            const c = r.sistemas[pid];
            return h("td", {}, c ? insignia(c.version, !c.integro ? "mal" : c.actualizable ? "aviso" : "bien") : "—");
          }))))));
      };
      const quitarMiembro = (ruta) => (miembros.length > 2 ? () => s.guardarGrupo(nombre, miembros.filter((r) => r !== ruta), "Quitado del grupo") : null);
      const el = h("div", { class: "tarjeta pila grupo" },
        h("div", { class: "fila separada" }, h("h3", { class: "fila" }, icono("conexiones"), nombre),
          h("div", { class: "chips" }, miembros.map((r) => {
            const quitarlo = quitarMiembro(r);
            return h("span", { class: "chip color-gris", title: r }, r.split(/[\\/]/).pop(),
              quitarlo ? h("button", { type: "button", class: "chip-quitar", "aria-label": `Quitar ${r.split(/[\\/]/).pop()} del grupo`, title: "Quitar del grupo", onclick: quitarlo }, icono("cerrar")) : null);
          }))),
        h("div", { class: "fila" },
          boton("Actualizar grupo", async () => informe("Actualizar grupo", await enviar("/api/grupos/actualizar", { nombre }),
            (f) => (f.actualizados || []).join(", ") || "al día"), { clase: "primario pequeno" }),
          boton("Verificar grupo", async () => informe("Verificar grupo", await enviar("/api/grupos/verificar", { nombre }),
            (f) => `${f.codigo ? "con problemas" : "bien"}${f.contratos && f.contratos !== "no instalado" ? ` · contratos ${f.contratos}` : ""}`), { clase: "pequeno" }),
          boton("Ver matriz", verMatriz, { clase: "pequeno" }),
          boton("Borrar grupo", async () => {
            if (await confirmar({ titulo: `Borrar el grupo «${nombre}»`, texto: "Solo se olvida el grupo; los proyectos siguen en tu lista y en sus carpetas.", si: "Borrar" })) {
              await enviar("/api/grupos/borrar", { nombre });
              grupos = await obtener("/api/grupos");
              s.pintar();
              s.pintarGrupos();
            }
          }, { clase: "fantasma pequeno" })),
        tabla);
      s.soltable(el, (a) => a.tipo === "proyecto" && !miembros.includes(a.valor),
        (a) => s.guardarGrupo(nombre, [...miembros, a.valor], `Añadido al grupo «${nombre}»`));
      return el;
    };
    return [h("div", { class: "fila separada" }, h("h2", { texto: "Grupos" }), boton("Nuevo grupo", nuevo, { clase: "pequeno", icono: "mas" })),
      h("p", { class: "tenue", texto: "Un grupo junta los repos de un mismo sistema (por ejemplo backend, frontend y landing) para actualizarlos y "
        + "verificarlos de una vez. Las carpetas y etiquetas solo ordenan tu lista; los grupos actúan sobre los proyectos. "
        + "Arrastra un proyecto sobre un grupo para añadirlo." }),
      Object.keys(s.grupos).length ? h("div", { class: "pila" }, Object.keys(s.grupos).map(tarjetaGrupo))
        : h("div", { class: "soltar-aqui", texto: "Aún no hay grupos." })];
  }
  s.seccionGrupos = seccionGrupos;

const nuevaCarpeta = async () => { await s.editarCarpeta(null); };
  s.nuevaCarpeta = nuevaCarpeta;
}
