// Diálogos para aplicar un flujo a proyectos y crear uno desde un proyecto.

import { obtener, enviar, nombreDe } from "../api.js";
import { h, vaciar, boton, insignia, avisar, dialogo } from "../ui.js";
import { diagrama, MODOS } from "../flujo.js";
import { sistemasTexto, proyectosTexto } from "./flujos.preferencias.js";

export async function aplicar(g, titulos) {
  const lista = (await obtener("/api/proyectos")).filter((p) => p.existe);
  if (!lista.length) return avisar("Primero añade algún proyecto en «Proyectos».", "mal");
  const marcados = new Set();
  const nuevoModo = MODOS[g.flujo?.modo]?.titulo || g.flujo?.modo;
  const filtro = h("input", { type: "search", placeholder: "Buscar proyecto…", "aria-label": "Buscar proyecto" });
  const filas = h("ul", { class: "lista desplazable lista-aplicar" });
  const resumenSeleccion = h("div", { class: "banda acento resumen-aplicar", role: "status" });
  const faltan = (p) => g.sistemas.filter((id) => !(p.sistemas || []).includes(id));

  const pintarResumen = () => {
    const elegidos = lista.filter((p) => marcados.has(p.ruta));
    const instalar = elegidos.reduce((n, p) => n + faltan(p).length, 0);
    resumenSeleccion.textContent = elegidos.length
      ? `${proyectosTexto(elegidos.length)} marcado${elegidos.length === 1 ? "" : "s"}. Se instalarán ${instalar} sistema${instalar === 1 ? "" : "s"} en total y el agente pasará a «${nuevoModo}».`
      : "Marca los proyectos donde quieres usar este flujo.";
  };
  const pintar = () => {
    const t = filtro.value.trim().toLowerCase();
    vaciar(filas, lista.filter((p) => !t || `${p.nombre} ${p.grupo}`.toLowerCase().includes(t)).map((p) => {
      const nuevos = faltan(p);
      const cambiaModo = p.modo !== (g.flujo?.modo || "manual");
      return h("li", {}, h("label", { class: "casilla", style: "flex:1" },
        h("input", { type: "checkbox", checked: marcados.has(p.ruta), onchange: (e) => { e.target.checked ? marcados.add(p.ruta) : marcados.delete(p.ruta); pintarResumen(); } }),
        h("span", { class: "espacio" }, h("b", { texto: p.nombre }), h("div", { class: "tenue", texto: `${p.grupo} · ${sistemasTexto((p.sistemas || []).length)} · ahora: ${MODOS[p.modo]?.titulo || "sin flujo"}` }))),
        h("span", { class: "fila", style: "gap:6px;justify-content:flex-end" },
          nuevos.length ? insignia(`+${nuevos.length} por instalar`, "aviso") : insignia("tiene todos", "bien"),
          cambiaModo ? insignia("cambia la forma", "acento") : null));
    }));
  };
  const todos = (si) => { lista.forEach((p) => si ? marcados.add(p.ruta) : marcados.delete(p.ruta)); pintar(); pintarResumen(); };
  filtro.addEventListener("input", pintar);
  pintar();
  pintarResumen();

  const repos = await dialogo({ titulo: `Aplicar «${g.nombre}»`, contenido: h("div", { class: "pila" },
    diagrama(g.flujo, titulos),
    h("p", { class: "tenue", texto: "En cada proyecto se instalan los sistemas que falten y se cambia la forma de trabajar. Los sistemas que ya tenga no se tocan." }),
    h("div", { class: "fila" }, h("div", { class: "espacio" }, filtro),
      h("button", { type: "button", class: "boton pequeno", onclick: () => todos(true) }, "Marcar todos"),
      h("button", { type: "button", class: "boton pequeno fantasma", onclick: () => todos(false) }, "Ninguno")),
    filas, resumenSeleccion),
    acciones: [{ texto: "Aplicar", clase: "primario", accion: () => marcados.size ? [...marcados] : (avisar("Marca al menos un proyecto", "mal"), false) }] });
  if (!repos) return;
  const resultados = await enviar("/api/flujos/aplicar", { id: g.id, repos });
  const fallos = resultados.filter((r) => r.error);
  await dialogo({ titulo: fallos.length ? "Aplicado con algunos problemas" : "Flujo aplicado", cancelar: "Cerrar",
    contenido: h("div", { class: "pila" },
      h("div", { class: `banda ${fallos.length ? "aviso" : "bien"}`, texto: fallos.length
        ? `Listo en ${resultados.length - fallos.length} de ${resultados.length}. Revisa los que muestran un problema.`
        : `Listo en ${proyectosTexto(resultados.length)}.` }),
      h("ul", { class: "lista" }, resultados.map((r) => h("li", {}, h("b", { class: "espacio", texto: nombreDe(r.ruta) }),
        r.error ? h("span", { class: "insignia mal", texto: r.error }) : insignia(r.instalados.length ? `${sistemasTexto(r.instalados.length)} instalado${r.instalados.length === 1 ? "" : "s"}` : "listo", "bien"))))) });
}

// Crear un flujo copiando los sistemas y la forma de trabajar de un proyecto.
export async function desdeProyecto() {
  const lista = (await obtener("/api/proyectos")).filter((p) => p.existe && (p.sistemas || []).length);
  if (!lista.length) { avisar("Ningún proyecto tiene sistemas instalados todavía.", "mal"); return null; }
  let elegido = null;
  const nombre = h("input", { type: "text", placeholder: "Ej.: Como en mi tienda online", "aria-label": "Nombre del flujo" });
  const descripcion = h("input", { type: "text", "aria-label": "Descripción" });
  const grupo = "origen-" + Math.random().toString(36).slice(2);
  const opciones = h("div", { class: "fichas", role: "radiogroup", "aria-label": "Proyecto de origen" }, lista.map((p) => h("label", { class: "ficha-sistema ficha-radio" },
    h("input", { type: "radio", name: grupo, onchange: () => { elegido = p; if (!nombre.value.trim()) nombre.value = `Como en ${p.nombre}`; } }),
    h("span", { class: "ficha-texto" }, h("b", { texto: p.nombre }),
      h("small", { texto: `${sistemasTexto(p.sistemas.length)} · ${MODOS[p.modo]?.titulo || "sin flujo propio"}` })))));
  return dialogo({ titulo: "Crear un flujo desde un proyecto", contenido: h("div", { class: "pila" },
    h("p", { class: "tenue", texto: "Se copian los sistemas instalados y la forma de trabajar del proyecto que elijas." }),
    opciones,
    h("label", { class: "campo" }, "Nombre", nombre),
    h("label", { class: "campo" }, "Descripción (opcional)", descripcion)),
  acciones: [{ texto: "Crear flujo", clase: "primario", accion: async () => {
    if (!elegido) { avisar("Elige un proyecto", "mal"); return false; }
    if (!nombre.value.trim()) { avisar("Ponle un nombre al flujo", "mal"); return false; }
    const id = await enviar("/api/flujos/desde-proyecto", { repo: elegido.ruta, nombre: nombre.value.trim(), descripcion: descripcion.value.trim() });
    avisar("Flujo creado");
    return id;
  } }] });
}
