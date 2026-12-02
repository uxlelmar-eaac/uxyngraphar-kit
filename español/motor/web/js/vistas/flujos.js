// Flujos guardados: plantillas de «qué sistemas y cómo trabaja el asistente» para reutilizar en cualquier proyecto.
// Pensado para quien no programa: cómo funciona en tres pasos, plantillas para empezar, buscador, filtros por forma de
// trabajar, un asistente de creación por pasos y una vista previa de qué cambiará en cada proyecto antes de aplicar.

import { obtener, enviar, catalogo, nombreDe } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, confirmar, avisar, dialogo, descargarJSON, ocupado } from "../ui.js";
import { diagrama, editorFlujo, resumen, iconoFlujo, MODOS, FLUJO_VACIO } from "../flujo.js";
import { aplicar, comoFunciona, desdeProyecto, editar, plantillas } from './flujos.acciones.js';

const FAMILIAS = { proceso: "Proceso", codigo: "Código", arquitectura: "Arquitectura", documentacion: "Documentación",
  seguridad: "Seguridad", producto: "Producto", plataforma: "Plataforma" };

const TRAZOS = {
  aplicar: "M5 12h14M13 6l6 6-6 6",
  editar: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  duplicar: "M8 8h11v11H8zM5 16V5h11",
  exportar: "M12 4v12M6 10l6 6 6-6M4 20h16",
  borrar: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13",
  proyecto: "M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  sistemas: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5",
  como: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 8v4l3 2",
};
const ico = (nombre) => {
  const svg = iconoFlujo("flecha");
  svg.querySelector("path").setAttribute("d", TRAZOS[nombre]);
  return svg;
};

// Lo que el usuario eligió en la barra sobrevive a «recargar» (que vuelve a pintar la vista entera).
const estado = { texto: "", modo: "", orden: leerPreferencia("orden", "nombre") };

function leerPreferencia(clave, defecto) {
  try { return localStorage.getItem(`uxyn-flujos-${clave}`) || defecto; } catch { return defecto; }
}
function guardarPreferencia(clave, valor) {
  try { localStorage.setItem(`uxyn-flujos-${clave}`, valor); } catch { /* sin almacenamiento: solo dura esta visita */ }
}

// Botón de solo icono con texto accesible y aviso al pasar el ratón.
function botonIcono(nombre, texto, accion, clase = "") {
  const b = h("button", { type: "button", class: `boton pequeno icono-solo ${clase}`.trim(), title: texto, "aria-label": texto }, ico(nombre));
  b.addEventListener("click", () => ocupado(b, accion));
  return b;
}

const sistemasTexto = (n) => `${n} sistema${n === 1 ? "" : "s"}`;
const proyectosTexto = (n) => `${n} proyecto${n === 1 ? "" : "s"}`;

export async function vista(_params, { ir, recargar }) {
  const [guardados, cat] = await Promise.all([obtener("/api/flujos"), catalogo()]);
  const titulos = cat.filter((m) => !(m.errores || []).length)
    .map((m) => ({ id: m.id, titulo: m.titulo, descripcion: m.descripcion, familia: m.familia }));
  const nombreSistema = (id) => (titulos.find((t) => t.id === id) || {}).titulo || id;

  const nuevo = async (opciones) => { if (await editar(null, titulos, opciones)) recargar(); };

  const importar = () => new Promise((resolver) => {
    const entrada = h("input", { type: "file", accept: ".json,application/json", hidden: true });
    entrada.addEventListener("change", async () => {
      try {
        const datos = JSON.parse(await entrada.files[0].text());
        await enviar("/api/flujos/importar", { datos });
        avisar("Flujo importado");
        recargar();
      } catch (e) {
        avisar(e instanceof SyntaxError ? "Ese archivo no es un flujo guardado válido." : e.message, "mal");
      }
      entrada.remove();
      resolver();
    });
    document.body.append(entrada);
    entrada.click();
  });

  const acciones = [
    boton("Importar", importar, { icono: "subir", titulo: "Añadir un flujo desde un archivo .json que te pasaron" }),
    boton("Desde un proyecto", async () => { if (await desdeProyecto()) recargar(); }, { icono: "proyectos", titulo: "Copiar los sistemas y la forma de trabajar de un proyecto que ya tienes" }),
    boton("Nuevo flujo", () => nuevo(), { clase: "primario", icono: "mas" }),
  ];
  const cab = cabecera("Flujos guardados", "Guarda una combinación de sistemas y una forma de trabajar, y aplícala a cualquier proyecto con un clic.", ...acciones);

  if (!guardados.length) {
    return h("div", { class: "vista-flujos" }, cab, comoFunciona(),
      h("section", { class: "seccion" }, h("h2", { texto: "Empieza con una plantilla" }),
        h("p", { class: "tenue", texto: "Elige cómo quieres que trabaje el asistente. Después solo tienes que marcar los sistemas." }),
        plantillas(nuevo)),
      h("div", { class: "banda acento otras-formas" }, iconoFlujo("pedido"),
        h("span", { class: "espacio", texto: "¿Ya tienes un proyecto configurado? Conviértelo en flujo y reutilízalo en los demás." }),
        boton("Usar un proyecto", async () => { if (await desdeProyecto()) recargar(); }, { clase: "pequeno" }),
        boton("Ver mis proyectos", () => ir("proyectos"), { clase: "pequeno fantasma" })));
  }

  // Barra de herramientas: buscar, filtrar por forma de trabajar y ordenar.
  const buscador = h("input", { type: "search", value: estado.texto, placeholder: "Buscar por nombre, descripción o sistema…", "aria-label": "Buscar flujos" });
  const cuenta = (modo) => guardados.filter((g) => !modo || (g.flujo?.modo || "manual") === modo).length;
  const chips = h("div", { class: "chips-filtro", role: "radiogroup", "aria-label": "Filtrar por forma de trabajar" });
  const pintarChips = () => vaciar(chips, [["", "Todos", null], ...Object.entries(MODOS).map(([id, m]) => [id, m.titulo, m.icono])]
    .filter(([id]) => !id || cuenta(id))
    .map(([id, texto, icono]) => h("button", { type: "button", class: "chip", role: "radio", "aria-checked": String(estado.modo === id),
      onclick: () => { estado.modo = id; pintarChips(); pintar(); } }, icono ? iconoFlujo(icono) : null, texto, h("span", { class: "chip-cuenta", texto: String(cuenta(id)) }))));
  const orden = h("select", { "aria-label": "Ordenar flujos" },
    [["nombre", "Nombre (A-Z)"], ["recientes", "Cambiados hace poco"], ["sistemas", "Más sistemas"]]
      .map(([v, t]) => h("option", { value: v, texto: t, selected: estado.orden === v })));
  const rejilla = h("div", { class: "rejilla rejilla-flujos" });
  const contador = h("span", { class: "tenue" });

  const texto = (g) => [g.nombre, g.descripcion, ...g.sistemas.map(nombreSistema), MODOS[g.flujo?.modo]?.titulo].join(" ").toLowerCase();
  function pintar() {
    const t = estado.texto.trim().toLowerCase();
    const visibles = guardados.filter((g) => (!estado.modo || (g.flujo?.modo || "manual") === estado.modo) && (!t || texto(g).includes(t)));
    const ordenar = { nombre: () => 0, recientes: (a, b) => String(b.actualizado || "").localeCompare(String(a.actualizado || "")),
      sistemas: (a, b) => b.sistemas.length - a.sistemas.length }[estado.orden] || (() => 0);
    visibles.sort(ordenar);
    contador.textContent = visibles.length === guardados.length ? `${guardados.length} flujo${guardados.length === 1 ? "" : "s"}`
      : `${visibles.length} de ${guardados.length}`;
    vaciar(rejilla, visibles.length ? visibles.map((g) => tarjeta(g)) : h("div", { class: "vacio" },
      h("h3", { texto: "Ningún flujo coincide" }), h("p", { texto: "Prueba con otra palabra o quita el filtro." }),
      boton("Quitar filtros", () => { estado.texto = ""; estado.modo = ""; buscador.value = ""; pintarChips(); pintar(); }, { clase: "pequeno" })));
  }
  buscador.addEventListener("input", () => { estado.texto = buscador.value; pintar(); });
  orden.addEventListener("change", () => { estado.orden = orden.value; guardarPreferencia("orden", orden.value); pintar(); });

  const tarjeta = (g) => {
    const modo = MODOS[g.flujo?.modo] || MODOS.manual;
    const visibles = g.sistemas.slice(0, 4);
    return h("article", { class: `tarjeta tarjeta-flujo tono-${modo.tono}` },
      h("div", { class: "tarjeta-flujo-cinta" }, iconoFlujo(modo.icono), h("span", { texto: modo.titulo })),
      h("div", { class: "tarjeta-flujo-cuerpo" },
        h("h3", { texto: g.nombre }),
        g.descripcion ? h("p", { class: "tenue", texto: g.descripcion }) : null,
        h("p", { class: "resumen-flujo", texto: resumen(g.flujo, titulos) }),
        diagrama(g.flujo, titulos, { compacto: true }),
        h("div", { class: "fila etiquetas-sistemas" }, visibles.map((id) => insignia(nombreSistema(id))),
          g.sistemas.length > visibles.length ? insignia(`+${g.sistemas.length - visibles.length} más`, "acento") : null,
          !g.sistemas.length ? h("span", { class: "tenue", texto: "Sin sistemas" }) : null),
        h("div", { class: "tenue meta-flujo" }, sistemasTexto(g.sistemas.length), g.actualizado ? ` · cambiado el ${fecha(g.actualizado)}` : "")),
      h("div", { class: "acciones tarjeta-flujo-pie" },
        boton("Aplicar a proyectos", () => aplicar(g, titulos), { clase: "primario pequeno", icono: "flecha" }),
        h("span", { class: "espacio" }),
        botonIcono("editar", "Editar", async () => { if (await editar(g, titulos)) recargar(); }),
        botonIcono("duplicar", "Duplicar", async () => { await enviar("/api/flujos/duplicar", { id: g.id }); avisar("Duplicado"); recargar(); }),
        botonIcono("exportar", "Exportar a un archivo para compartirlo", async () => descargarJSON(`${g.id}.uxyngraphar-flujo.json`, await obtener("/api/flujos/exportar", { id: g.id }))),
        botonIcono("borrar", "Borrar", async () => {
          if (!(await confirmar({ titulo: `Borrar «${g.nombre}»`, texto: "Se borra de tu biblioteca. Los proyectos donde ya lo aplicaste no cambian.", si: "Borrar", peligro: true }))) return;
          await enviar("/api/flujos/borrar", { id: g.id });
          avisar("Borrado");
          recargar();
        }, "peligro")));
  };

  pintarChips();
  pintar();
  const ayuda = h("details", { class: "como-funciona-plegable", open: leerPreferencia("ayuda", "abierta") === "abierta" },
    h("summary", { texto: "¿Cómo funcionan los flujos? · Plantillas para empezar" }), comoFunciona(), plantillas(nuevo));
  ayuda.addEventListener("toggle", () => guardarPreferencia("ayuda", ayuda.open ? "abierta" : "cerrada"));
  return h("div", { class: "vista-flujos" }, cab, ayuda,
    h("div", { class: "barra-flujos" }, h("div", { class: "espacio buscador-flujos" }, buscador), orden),
    h("div", { class: "fila separada" }, chips, contador),
    rejilla);
}

const fecha = (texto) => {
  const [d] = String(texto).split(" ");
  const [a, m, dia] = d.split("-");
  return a && m && dia ? `${Number(dia)}/${Number(m)}/${a}` : texto;
};



// Aplicar: elegir proyectos viendo antes qué cambiará en cada uno.

// Crear un flujo copiando los sistemas y la forma de trabajar de un proyecto.

// Crear (g = null) o editar un flujo guardado, en cuatro pasos. Resuelve con el id guardado o null.
