// Flujos guardados: workspace compacto Master-Detail con lista limpia a la izquierda,
// inspector con diagrama en vivo a la derecha y editor rápido en 1 sola pantalla.

import { obtener, enviar, catalogo, nombreDe } from "../api.js";
import { h, vaciar, boton, insignia, confirmar, avisar, dialogo, descargarJSON, icono, menu } from "../ui.js";
import { diagrama, editorFlujo, resumen, iconoFlujo, MODOS, FLUJO_VACIO } from "../flujo.js";

const FAMILIAS = { proceso: "Proceso", codigo: "Código", arquitectura: "Arquitectura", documentacion: "Documentación",
  seguridad: "Seguridad", producto: "Producto", plataforma: "Plataforma" };

const estado = {
  texto: "",
  modo: "",
  orden: leerPreferencia("orden", "nombre"),
  seleccionado: "",
  listaColapsada: leerPreferencia("lista-colapsada", "0") === "1",
};

function leerPreferencia(clave, defecto) {
  try { return localStorage.getItem(`uxyn-flujos-${clave}`) || defecto; } catch { return defecto; }
}
function guardarPreferencia(clave, valor) {
  try { localStorage.setItem(`uxyn-flujos-${clave}`, valor); } catch { /* */ }
}

const sistemasTexto = (n) => `${n} sistema${n === 1 ? "" : "s"}`;
const proyectosTexto = (n) => `${n} proyecto${n === 1 ? "" : "s"}`;

const fecha = (texto) => {
  const [d] = String(texto || "").split(" ");
  const [a, m, dia] = d.split("-");
  return a && m && dia ? `${Number(dia)}/${Number(m)}/${a}` : texto;
};

export async function vista(_params, { ir, recargar }) {
  const [guardados, cat] = await Promise.all([obtener("/api/flujos"), catalogo(true)]);
  const todosMeta = new Map((cat || []).map((m) => [m.id, m]));
  const titulos = (cat || []).map((m) => ({
    id: m.id,
    titulo: m.titulo || m.id,
    descripcion: m.descripcion || "",
    familia: m.familia || "",
  }));
  const metaSistema = (id) => todosMeta.get(id) || { id, titulo: id, descripcion: "", familia: "" };
  const nombreSistema = (id) => metaSistema(id).titulo || id;

  // Modo del panel derecho: "detalle" | "editar" | "plantillas"
  let panelModo = guardados.length ? "detalle" : "plantillas";
  let borrador = null; // { g, modoInicial }

  if (guardados.length) {
    if (!estado.seleccionado || !guardados.some((g) => g.id === estado.seleccionado)) {
      estado.seleccionado = guardados[0].id;
    }
  } else {
    estado.seleccionado = "";
  }

  const importar = () => new Promise((resolver) => {
    const entrada = h("input", { type: "file", accept: ".json,application/json", hidden: true });
    entrada.addEventListener("change", async () => {
      try {
        const datos = JSON.parse(await entrada.files[0].text());
        const id = await enviar("/api/flujos/importar", { datos });
        if (id) estado.seleccionado = id;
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

  function abrirEditor(g = null, { modo = null } = {}) {
    borrador = { g, modo };
    panelModo = "editar";
    pintarLista();
    pintarDerecha();
  }

  function abrirDetalle(id) {
    estado.seleccionado = id;
    panelModo = "detalle";
    borrador = null;
    pintarLista();
    pintarDerecha();
  }

  // Barra superior compacta (32px) ----------------------------------------------------------------------------------
  const buscador = h("input", {
    type: "search",
    class: "flujos-buscar",
    value: estado.texto,
    placeholder: "Buscar flujo o sistema…",
    "aria-label": "Buscar flujos",
  });
  const orden = h("select", { class: "flujos-orden", "aria-label": "Ordenar flujos" },
    [["nombre", "Orden: A–Z"], ["recientes", "Recientes"], ["sistemas", "Más sistemas"]]
      .map(([v, t]) => h("option", { value: v, texto: t, selected: estado.orden === v })));

  let cuerpo;
  const btnAlternarLista = h("button", {
    type: "button",
    class: `boton pequeno solo-icono flujos-toggle-lista${estado.listaColapsada ? " colapsada" : ""}`,
    title: estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos",
    "aria-label": estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos",
    "aria-expanded": String(!estado.listaColapsada),
    onclick: () => alternarLista(!estado.listaColapsada),
  }, icono("plegar"));

  function alternarLista(colapsar) {
    estado.listaColapsada = Boolean(colapsar);
    guardarPreferencia("lista-colapsada", estado.listaColapsada ? "1" : "0");
    cuerpo?.classList.toggle("lista-colapsada", estado.listaColapsada);
    btnAlternarLista.classList.toggle("colapsada", estado.listaColapsada);
    const lbl = estado.listaColapsada ? "Mostrar lista de flujos" : "Ocultar lista de flujos";
    btnAlternarLista.title = lbl;
    btnAlternarLista.setAttribute("aria-label", lbl);
    btnAlternarLista.setAttribute("aria-expanded", String(!estado.listaColapsada));
  }

  const barraSuperior = h("div", { class: "flujos-cabecera-compacta" },
    h("div", { class: "flujos-barra-izq" }, btnAlternarLista, buscador, orden),
    h("div", { class: "flujos-barra-der" },
      boton("Desde proyecto", async () => {
        const id = await desdeProyecto();
        if (id) { estado.seleccionado = id; recargar(); }
      }, { clase: "pequeno", icono: "proyectos", titulo: "Copiar los sistemas y la forma de trabajar de un proyecto" }),
      boton("Importar", importar, { clase: "pequeno", icono: "subir", titulo: "Importar flujo (.json)" }),
      boton("Nuevo flujo", () => abrirEditor(null), { clase: "primario pequeno", icono: "mas" })));

  // Píldoras de filtro por modo -------------------------------------------------------------------------------------
  const barraFiltros = h("div", { class: "flujos-filtros-fila" });
  const cuenta = (modo) => guardados.filter((g) => !modo || (g.flujo?.modo || "manual") === modo).length;
  function pintarFiltros() {
    const items = [["", "Todos"], ...Object.entries(MODOS).map(([id, m]) => [id, m.titulo])]
      .filter(([id]) => !id || cuenta(id));
    vaciar(barraFiltros,
      h("div", { class: "proyectos-pildoras", role: "radiogroup", "aria-label": "Filtrar por modo" },
        ...items.map(([id, label]) => h("button", {
          type: "button",
          class: "proyecto-pildora",
          role: "radio",
          "aria-pressed": String(estado.modo === id),
          "aria-checked": String(estado.modo === id),
          onclick: () => { estado.modo = id; pintarFiltros(); pintarLista(); },
        }, h("span", { texto: label }), h("span", { class: "proyecto-pildora-num", texto: String(cuenta(id)) })))),
      (estado.texto || estado.modo)
        ? h("button", { type: "button", class: "enlace", texto: "Limpiar", onclick: () => {
          estado.texto = ""; estado.modo = ""; buscador.value = ""; pintarFiltros(); pintarLista();
        } })
        : null);
  }

  // Lista izquierda (Master) ----------------------------------------------------------------------------------------
  const listaNodo = h("div", { class: "flujos-lista-scroll", role: "list" });
  const derechaNodo = h("section", { class: "flujos-detalle-panel", "aria-label": "Detalle y editor de flujo" });

  const textoDe = (g) => [g.nombre, g.descripcion, ...g.sistemas.map(nombreSistema), MODOS[g.flujo?.modo]?.titulo].join(" ").toLowerCase();

  const opcionesFlujo = (g) => [
    { texto: "Aplicar a proyectos…", icono: "flecha", accion: () => aplicar(g, titulos) },
    { texto: "Editar", icono: "editar", accion: () => abrirEditor(g) },
    { texto: "Duplicar", icono: "copiar", accion: async () => {
      const id = await enviar("/api/flujos/duplicar", { id: g.id });
      if (id) estado.seleccionado = id;
      avisar("Flujo duplicado");
      recargar();
    } },
    { texto: "Exportar (.json)", icono: "descargar", accion: async () => descargarJSON(`${g.id}.uxyngraphar-flujo.json`, await obtener("/api/flujos/exportar", { id: g.id })) },
    "-",
    { texto: "Borrar…", icono: "basura", peligro: true, accion: async () => {
      if (!(await confirmar({ titulo: `Borrar «${g.nombre}»`, texto: "Se borra de tu biblioteca. Los proyectos donde ya lo aplicaste no cambian.", si: "Borrar", peligro: true }))) return;
      await enviar("/api/flujos/borrar", { id: g.id });
      if (estado.seleccionado === g.id) estado.seleccionado = "";
      avisar("Flujo borrado");
      recargar();
    } },
  ];

  function filaFlujo(g) {
    const modo = MODOS[g.flujo?.modo] || MODOS.manual;
    const activo = panelModo === "detalle" && estado.seleccionado === g.id;
    const btnMenu = h("button", {
      type: "button",
      class: "boton fantasma pequeno solo-icono proyecto-accion-sutil",
      title: `Opciones de ${g.nombre}`,
      "aria-label": `Opciones de ${g.nombre}`,
      "aria-haspopup": "menu",
      onclick: (e) => { e.stopPropagation(); menu(e.currentTarget, opcionesFlujo(g)); },
    }, icono("puntos"));

    return h("article", {
      class: `flujo-fila tono-${modo.tono}${activo ? " activo" : ""}`,
      role: "listitem",
      onclick: () => abrirDetalle(g.id),
    },
      h("span", { class: "flujo-fila-punto", title: modo.titulo, "aria-hidden": "true" }),
      h("div", { class: "flujo-fila-centro" },
        h("strong", { class: "flujo-fila-nombre", texto: g.nombre }),
        h("div", { class: "flujo-fila-meta" },
          h("span", { class: "flujo-fila-modo", texto: modo.titulo }),
          h("span", { class: "proyecto-meta-sep", "aria-hidden": "true", texto: "·" }),
          h("span", { texto: sistemasTexto(g.sistemas.length) }))),
      btnMenu);
  }

  function pintarLista() {
    if (!guardados.length) {
      vaciar(listaNodo,
        h("div", { class: "flujos-lista-vacia" },
          h("p", { class: "tenue", texto: "Todavía no tienes flujos guardados." }),
          boton("Crear el primero", () => abrirEditor(null), { clase: "primario pequeno", icono: "mas" })));
      return;
    }
    const t = estado.texto.trim().toLowerCase();
    const visibles = guardados.filter((g) => (!estado.modo || (g.flujo?.modo || "manual") === estado.modo) && (!t || textoDe(g).includes(t)));
    const cmp = {
      nombre: (a, b) => a.nombre.localeCompare(b.nombre, "es", { sensitivity: "base" }),
      recientes: (a, b) => String(b.actualizado || "").localeCompare(String(a.actualizado || "")),
      sistemas: (a, b) => b.sistemas.length - a.sistemas.length,
    }[estado.orden] || (() => 0);
    visibles.sort(cmp);
    vaciar(listaNodo, visibles.length
      ? visibles.map(filaFlujo)
      : h("div", { class: "flujos-lista-vacia" },
        h("p", { class: "tenue", texto: "Ningún flujo coincide." })));
  }

  // Panel derecho: Detalle / Editor 1 pantalla / Plantillas ---------------------------------------------------------
  function pintarPlantillas() {
    vaciar(derechaNodo,
      h("div", { class: "flujos-detalle-scroll" },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", {},
            h("h2", { texto: "Empieza con una plantilla" }),
            h("p", { class: "tenue", style: "margin:4px 0 0", texto: "Elige cómo quieres que trabaje el agente y marca los sistemas en un solo paso." }))),
        h("div", { class: "plantillas flujos-plantillas-compactas" },
          Object.entries(MODOS).map(([id, m]) => h("button", {
            type: "button",
            class: `plantilla tono-${m.tono}`,
            onclick: () => abrirEditor(null, { modo: id }),
          },
            h("span", { class: "plantilla-icono" }, iconoFlujo(m.icono)),
            h("b", { texto: m.titulo }),
            h("span", { class: "tenue", texto: m.texto }),
            h("span", { class: "plantilla-ir" }, "Usar", iconoFlujo("flecha"))))),
        h("div", { class: "banda acento otras-formas" },
          iconoFlujo("pedido"),
          h("span", { class: "espacio", texto: "¿Ya tienes un proyecto configurado? Conviértelo en flujo en 1 clic." }),
          boton("Desde proyecto", async () => {
            const id = await desdeProyecto();
            if (id) { estado.seleccionado = id; recargar(); }
          }, { clase: "pequeno" }),
          boton("Ir a Proyectos", () => ir("proyectos"), { clase: "pequeno fantasma" }))));
  }

  function pasoTimeline(id, { numero = null, etiqueta = "", iconoNombre = "", destacado = false } = {}) {
    const m = metaSistema(id);
    const fam = m.familia ? (FAMILIAS[m.familia] || m.familia) : "";
    return h("button", {
      type: "button",
      class: `flujo-paso-item${destacado ? " destacado" : ""}`,
      title: `Abrir «${m.titulo || id}» en Editor`,
      onclick: () => ir("editor", { sistema: id }),
    },
      h("span", { class: `flujo-paso-marca${numero ? " numerado" : ""}`, texto: numero ? String(numero) : "" },
        numero ? null : (iconoNombre ? iconoFlujo(iconoNombre) : icono("carpeta"))),
      h("div", { class: "flujo-paso-info" },
        h("div", { class: "flujo-paso-cabeza" },
          h("strong", { class: "flujo-paso-titulo", texto: m.titulo || id }),
          etiqueta ? h("span", { class: `flujo-paso-rol${destacado ? " principal" : ""}`, texto: etiqueta }) : null,
          fam ? h("span", { class: "flujo-paso-fam", texto: fam }) : null),
        m.descripcion ? h("p", { class: "flujo-paso-desc", texto: m.descripcion }) : null),
      h("span", { class: "flujo-paso-ir", "aria-hidden": "true" }, icono("editar")));
  }

  function pipelineVisual(g) {
    const f = g.flujo || {};
    const modoId = f.modo || "manual";
    const modo = MODOS[modoId] || MODOS.manual;
    const mostrados = new Set();
    const pasos = [];

    if (modoId === "secuencia" && (f.secuencia || []).length) {
      f.secuencia.forEach((id, i) => {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { numero: i + 1 }));
      });
    } else if (modoId === "trabajar_con") {
      if (f.trabajar_con) {
        mostrados.add(f.trabajar_con);
        pasos.push(pasoTimeline(f.trabajar_con, { etiqueta: "Sistema base", iconoNombre: "ancla", destacado: true }));
      }
      for (const id of (f.leer_por_defecto || [])) {
        if (!mostrados.has(id)) {
          mostrados.add(id);
          pasos.push(pasoTimeline(id, { etiqueta: "Contexto", iconoNombre: "ojo" }));
        }
      }
    } else if (modoId === "leer_por_defecto") {
      for (const id of (f.leer_por_defecto || [])) {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { etiqueta: "Presente", iconoNombre: "ojo" }));
      }
    } else {
      for (const id of (g.sistemas || [])) {
        mostrados.add(id);
        pasos.push(pasoTimeline(id, { etiqueta: "Bajo demanda" }));
      }
    }

    const extras = (g.sistemas || []).filter((id) => !mostrados.has(id));
    const subtituloModo = modoId === "secuencia"
      ? `Ejecuta ${pasos.length} paso${pasos.length === 1 ? "" : "s"} en orden estricto, uno tras otro.`
      : modoId === "trabajar_con"
        ? "Aplica siempre el sistema base y mantiene el resto como contexto."
        : (modo.texto || resumen(f, titulos));

    const timeline = h("div", { class: "flujo-timeline" },
      h("div", { class: "flujo-extremo inicio" },
        h("span", { class: "flujo-extremo-icono" }, iconoFlujo("pedido")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { texto: "Tu pedido" }),
          h("span", { class: "tenue", texto: subtituloModo }))),
      pasos.length
        ? h("div", { class: "flujo-timeline-pasos" }, ...pasos)
        : h("div", { class: "flujo-timeline-vacio tenue", texto: "Sin pasos configurados todavía. Pulsa Editar para añadir sistemas." }),
      h("div", { class: "flujo-extremo fin" },
        h("span", { class: "flujo-extremo-icono" }, iconoFlujo("resultado")),
        h("div", { class: "flujo-extremo-texto" },
          h("b", { texto: "Resultado" }),
          h("span", { class: "tenue", texto: "Entregable validado con las reglas del flujo." }))));

    return { timeline, extras };
  }

  function pintarDetalle(g) {
    if (!g) { pintarPlantillas(); return; }
    const modo = MODOS[g.flujo?.modo] || MODOS.manual;
    const { timeline, extras } = pipelineVisual(g);
    vaciar(derechaNodo,
      h("div", { class: `flujos-detalle-scroll tono-${modo.tono}` },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", { class: "flujos-detalle-fila1" },
            h("div", { class: "flujos-detalle-titulo" },
              h("h2", { texto: g.nombre }),
              h("span", { class: `insignia flujos-modo-badge tono-${modo.tono}` }, iconoFlujo(modo.icono), modo.titulo),
              h("span", { class: "tenue meta-flujo", texto: `${sistemasTexto(g.sistemas.length)}${g.actualizado ? ` · ${fecha(g.actualizado)}` : ""}` })),
            h("div", { class: "fila flujos-detalle-acciones" },
              boton("Aplicar a proyectos", () => aplicar(g, titulos), { clase: "primario pequeno", icono: "flecha" }),
              boton("Editar", () => abrirEditor(g), { clase: "pequeno", icono: "editar" }),
              h("button", {
                type: "button",
                class: "boton fantasma pequeno solo-icono",
                title: "Más opciones",
                "aria-label": "Más opciones",
                "aria-haspopup": "menu",
                onclick: (e) => menu(e.currentTarget, opcionesFlujo(g)),
              }, icono("puntos")))),
          g.descripcion ? h("p", { class: "tenue flujos-detalle-desc", texto: g.descripcion }) : null),
        h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", texto: "Recorrido del agente" }),
          timeline),
        extras.length ? h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", texto: `Otros sistemas disponibles (${extras.length})` }),
          h("div", { class: "fila etiquetas-sistemas" },
            extras.map((id) => h("button", {
              type: "button",
              class: "proyecto-sistema-chip",
              title: `Abrir «${nombreSistema(id)}» en Editor`,
              onclick: () => ir("editor", { sistema: id }),
            }, icono("carpeta"), h("span", { texto: nombreSistema(id) }))))) : null));
  }

  function pintarEditorEnLinea(g, modoInicial) {
    const datos = g ? structuredClone(g) : { nombre: "", descripcion: "", sistemas: [], flujo: { ...FLUJO_VACIO, ...(modoInicial ? { modo: modoInicial } : {}) } };
    const nombre = h("input", { type: "text", value: datos.nombre, placeholder: "Ej.: Frontend con accesibilidad", "aria-label": "Nombre del flujo" });
    const descripcion = h("textarea", {
      rows: 2,
      class: "flujos-desc-area",
      placeholder: "Descripción breve (opcional)",
      "aria-label": "Descripción",
    });
    descripcion.value = datos.descripcion || "";
    if (!g && modoInicial) nombre.value = `Mi flujo · ${MODOS[modoInicial].titulo.toLowerCase()}`;

    const flujo = { ...FLUJO_VACIO, ...(datos.flujo || {}) };
    flujo.secuencia = [...(flujo.secuencia || [])];
    flujo.leer_por_defecto = [...(flujo.leer_por_defecto || [])];
    const elegidos = new Set(datos.sistemas || []);
    // Asegurar que todos los referenciados en el flujo estén en elegidos
    if (flujo.trabajar_con) elegidos.add(flujo.trabajar_con);
    flujo.secuencia.forEach((id) => elegidos.add(id));
    flujo.leer_por_defecto.forEach((id) => elegidos.add(id));

    const selectorModo = h("div", { class: "flujos-modos-fila", role: "radiogroup", "aria-label": "Forma de trabajar" });
    const zonaRecorrido = h("div", { class: "flujos-builder-recorrido" });
    const cuentaRecorrido = h("span", { class: "insignia acento" });

    // Catálogo izquierdo
    const familias = [...new Set(titulos.map((t) => t.familia).filter(Boolean))].sort();
    let familia = "";
    const filtro = h("input", { type: "search", class: "flujos-cat-buscar", placeholder: "Buscar sistema para añadir…", "aria-label": "Buscar sistemas" });
    const chipsFamilia = h("div", { class: "proyectos-pildoras" });
    const listaCatalogo = h("div", { class: "flujos-catalogo-lista", role: "list" });

    function sincronizarFlujoAlCambiarModo(nuevoModo) {
      flujo.modo = nuevoModo;
      const todos = [...elegidos];
      if (nuevoModo === "secuencia") {
        // Conserva orden existente y agrega los que faltan
        flujo.secuencia = [...flujo.secuencia.filter((id) => elegidos.has(id)), ...todos.filter((id) => !flujo.secuencia.includes(id))];
      } else if (nuevoModo === "trabajar_con") {
        if (!flujo.trabajar_con || !elegidos.has(flujo.trabajar_con)) {
          flujo.trabajar_con = todos[0] || null;
        }
        flujo.leer_por_defecto = todos.filter((id) => id !== flujo.trabajar_con);
      } else if (nuevoModo === "leer_por_defecto") {
        flujo.leer_por_defecto = [...todos];
      }
    }

    function anadirSistema(id) {
      elegidos.add(id);
      if (flujo.modo === "secuencia") {
        if (!flujo.secuencia.includes(id)) flujo.secuencia.push(id);
      } else if (flujo.modo === "trabajar_con") {
        if (!flujo.trabajar_con) flujo.trabajar_con = id;
        else if (flujo.trabajar_con !== id && !flujo.leer_por_defecto.includes(id)) flujo.leer_por_defecto.push(id);
      } else if (flujo.modo === "leer_por_defecto") {
        if (!flujo.leer_por_defecto.includes(id)) flujo.leer_por_defecto.push(id);
      }
      pintarCatalogo();
      pintarRecorrido();
    }

    function quitarSistema(id) {
      elegidos.delete(id);
      flujo.secuencia = flujo.secuencia.filter((x) => x !== id);
      flujo.leer_por_defecto = flujo.leer_por_defecto.filter((x) => x !== id);
      if (flujo.trabajar_con === id) {
        flujo.trabajar_con = flujo.leer_por_defecto.shift() || [...elegidos][0] || null;
      }
      pintarCatalogo();
      pintarRecorrido();
    }

    function hacerBase(id) {
      const anterior = flujo.trabajar_con;
      flujo.trabajar_con = id;
      flujo.leer_por_defecto = flujo.leer_por_defecto.filter((x) => x !== id);
      if (anterior && anterior !== id && elegidos.has(anterior) && !flujo.leer_por_defecto.includes(anterior)) {
        flujo.leer_por_defecto.unshift(anterior);
      }
      pintarRecorrido();
    }

    function pintarSelectorModo() {
      vaciar(selectorModo,
        ...Object.entries(MODOS).map(([id, m]) => h("button", {
          type: "button",
          role: "radio",
          class: `flujo-modo-opcion tono-${m.tono}`,
          "aria-checked": String(flujo.modo === id),
          title: m.texto,
          onclick: () => {
            sincronizarFlujoAlCambiarModo(id);
            pintarSelectorModo();
            pintarRecorrido();
          },
        },
          h("span", { class: "flujo-modo-op-ico" }, iconoFlujo(m.icono)),
          h("span", { class: "flujo-modo-op-txt" },
            h("b", { texto: m.titulo }),
            h("small", { texto: m.ejemplo || m.texto })))));
    }

    function pintarChipsFam() {
      vaciar(chipsFamilia,
        [["", "Todos"], ...familias.map((f) => [f, FAMILIAS[f] || f])].map(([id, texto]) => h("button", {
          type: "button",
          class: "proyecto-pildora",
          "aria-pressed": String(familia === id),
          onclick: () => { familia = id; pintarChipsFam(); pintarCatalogo(); },
        }, texto)));
    }

    function pintarCatalogo() {
      const t = filtro.value.trim().toLowerCase();
      const visibles = titulos.filter((p) => (!familia || p.familia === familia)
        && (!t || `${p.titulo} ${p.id} ${p.descripcion}`.toLowerCase().includes(t)));
      vaciar(listaCatalogo, visibles.length ? visibles.map((p) => {
        const enFlujo = elegidos.has(p.id);
        return h("button", {
          type: "button",
          class: `flujo-cat-item${enFlujo ? " incluido" : ""}`,
          role: "listitem",
          onclick: () => (enFlujo ? quitarSistema(p.id) : anadirSistema(p.id)),
        },
          h("span", { class: "flujo-cat-marca", "aria-hidden": "true" }, enFlujo ? iconoFlujo("resultado") : iconoFlujo("mas")),
          h("div", { class: "flujo-cat-info" },
            h("strong", { texto: p.titulo }),
            p.familia ? h("span", { class: "flujo-paso-fam", texto: FAMILIAS[p.familia] || p.familia }) : null));
      }) : h("p", { class: "tenue", style: "padding:12px;margin:0", texto: "No hay sistemas que coincidan." }));
    }

    let arrastradoIdx = null;
    function pintarRecorrido() {
      const modo = MODOS[flujo.modo] || MODOS.manual;
      cuentaRecorrido.textContent = sistemasTexto(elegidos.size);
      zonaRecorrido.className = `flujos-builder-recorrido tono-${modo.tono}`;

      let items = [];
      if (flujo.modo === "secuencia") {
        const lista = [...flujo.secuencia.filter((id) => elegidos.has(id)), ...[...elegidos].filter((id) => !flujo.secuencia.includes(id))];
        flujo.secuencia = lista;
        items = lista.map((id, i) => {
          const m = metaSistema(id);
          const mover = (d) => {
            const j = i + d;
            [flujo.secuencia[i], flujo.secuencia[j]] = [flujo.secuencia[j], flujo.secuencia[i]];
            pintarRecorrido();
          };
          const row = h("div", { class: "flujo-paso-item editable", draggable: true },
            h("span", { class: "asa", title: "Arrastra para reordenar", "aria-hidden": "true" }, icono("asa")),
            h("span", { class: "flujo-paso-marca numerado", texto: String(i + 1) }),
            h("div", { class: "flujo-paso-info" },
              h("div", { class: "flujo-paso-cabeza" },
                h("strong", { class: "flujo-paso-titulo", texto: m.titulo || id }),
                m.familia ? h("span", { class: "flujo-paso-fam", texto: FAMILIAS[m.familia] || m.familia }) : null)),
            h("div", { class: "flujo-paso-controles" },
              h("button", { type: "button", class: "boton fantasma pequeno solo-icono", disabled: i === 0, title: "Subir", "aria-label": "Subir paso", onclick: () => mover(-1) }, "↑"),
              h("button", { type: "button", class: "boton fantasma pequeno solo-icono", disabled: i === lista.length - 1, title: "Bajar", "aria-label": "Bajar paso", onclick: () => mover(1) }, "↓"),
              h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: "Quitar del flujo", "aria-label": "Quitar", onclick: () => quitarSistema(id) }, icono("cerrar"))));
          row.addEventListener("dragstart", () => { arrastradoIdx = i; row.classList.add("arrastrando"); });
          row.addEventListener("dragend", () => { arrastradoIdx = null; row.classList.remove("arrastrando"); });
          row.addEventListener("dragover", (e) => { e.preventDefault(); row.classList.add("destino"); });
          row.addEventListener("dragleave", () => row.classList.remove("destino"));
          row.addEventListener("drop", (e) => {
            e.preventDefault();
            row.classList.remove("destino");
            if (arrastradoIdx === null || arrastradoIdx === i) return;
            const [mov] = flujo.secuencia.splice(arrastradoIdx, 1);
            flujo.secuencia.splice(i, 0, mov);
            pintarRecorrido();
          });
          return row;
        });
      } else if (flujo.modo === "trabajar_con") {
        const ordenados = [];
        if (flujo.trabajar_con && elegidos.has(flujo.trabajar_con)) ordenados.push(flujo.trabajar_con);
        for (const id of elegidos) if (!ordenados.includes(id)) ordenados.push(id);
        items = ordenados.map((id) => {
          const esBase = flujo.trabajar_con === id;
          const m = metaSistema(id);
          return h("div", { class: `flujo-paso-item editable${esBase ? " destacado" : ""}` },
            h("span", { class: "flujo-paso-marca" }, iconoFlujo(esBase ? "ancla" : "ojo")),
            h("div", { class: "flujo-paso-info" },
              h("div", { class: "flujo-paso-cabeza" },
                h("strong", { class: "flujo-paso-titulo", texto: m.titulo || id }),
                h("span", { class: `flujo-paso-rol${esBase ? " principal" : ""}`, texto: esBase ? "Sistema base" : "Contexto" }))),
            h("div", { class: "flujo-paso-controles" },
              !esBase ? h("button", { type: "button", class: "boton fantasma pequeno", title: "Establecer como sistema base", onclick: () => hacerBase(id) }, "Hacer base") : null,
              h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: "Quitar del flujo", "aria-label": "Quitar", onclick: () => quitarSistema(id) }, icono("cerrar"))));
        });
      } else {
        const etiqueta = flujo.modo === "leer_por_defecto" ? "Presente" : "Bajo demanda";
        const ic = flujo.modo === "leer_por_defecto" ? "ojo" : "";
        items = [...elegidos].map((id) => {
          const m = metaSistema(id);
          return h("div", { class: "flujo-paso-item editable" },
            h("span", { class: "flujo-paso-marca" }, ic ? iconoFlujo(ic) : icono("carpeta")),
            h("div", { class: "flujo-paso-info" },
              h("div", { class: "flujo-paso-cabeza" },
                h("strong", { class: "flujo-paso-titulo", texto: m.titulo || id }),
                h("span", { class: "flujo-paso-rol", texto: etiqueta }))),
            h("div", { class: "flujo-paso-controles" },
              h("button", { type: "button", class: "boton fantasma pequeno solo-icono", title: "Quitar del flujo", "aria-label": "Quitar", onclick: () => quitarSistema(id) }, icono("cerrar"))));
        });
      }

      vaciar(zonaRecorrido,
        h("div", { class: "flujo-timeline" },
          h("div", { class: "flujo-extremo inicio" },
            h("span", { class: "flujo-extremo-icono" }, iconoFlujo("pedido")),
            h("div", { class: "flujo-extremo-texto" },
              h("b", { texto: "Tu pedido" }),
              h("span", { class: "tenue", texto: modo.texto }))),
          items.length
            ? h("div", { class: "flujo-timeline-pasos" }, ...items)
            : h("div", { class: "flujo-timeline-vacio tenue", texto: "Haz clic en cualquier sistema de la izquierda para añadirlo al flujo." }),
          h("div", { class: "flujo-extremo fin" },
            h("span", { class: "flujo-extremo-icono" }, iconoFlujo("resultado")),
            h("div", { class: "flujo-extremo-texto" },
              h("b", { texto: "Resultado" })))));
    }

    filtro.addEventListener("input", pintarCatalogo);
    pintarSelectorModo();
    pintarChipsFam();
    pintarCatalogo();
    pintarRecorrido();

    const cancelar = () => {
      borrador = null;
      panelModo = guardados.length ? "detalle" : "plantillas";
      pintarLista();
      pintarDerecha();
    };

    const guardar = async () => {
      if (!nombre.value.trim()) { avisar("Ponle un nombre al flujo", "mal"); nombre.focus(); return; }
      const sistemasFinal = [...elegidos];
      const flujoFinal = {
        ...FLUJO_VACIO,
        ...flujo,
        secuencia: flujo.modo === "secuencia" ? flujo.secuencia.filter((id) => elegidos.has(id)) : [],
        trabajar_con: flujo.modo === "trabajar_con" && elegidos.has(flujo.trabajar_con) ? flujo.trabajar_con : null,
        leer_por_defecto: (flujo.modo === "leer_por_defecto" || flujo.modo === "trabajar_con")
          ? sistemasFinal.filter((id) => id !== flujo.trabajar_con)
          : [],
      };
      const id = await enviar("/api/flujos/guardar", {
        flujo: {
          id: g?.id,
          nombre: nombre.value.trim(),
          descripcion: descripcion.value.trim(),
          sistemas: sistemasFinal,
          flujo: flujoFinal,
        },
      });
      if (id) estado.seleccionado = id;
      avisar(g ? "Flujo actualizado" : "Flujo creado");
      recargar();
    };

    vaciar(derechaNodo,
      h("div", { class: "flujos-detalle-scroll flujos-editor-una-pantalla" },
        h("div", { class: "flujos-detalle-cabeza" },
          h("div", { class: "flujos-detalle-fila1" },
            h("h2", { texto: g ? `Editar «${g.nombre}»` : "Nuevo flujo" }),
            h("div", { class: "fila flujos-detalle-acciones" },
              boton("Cancelar", cancelar, { clase: "fantasma pequeno" }),
              boton("Guardar flujo", guardar, { clase: "primario pequeno", icono: "check" })))),
        h("div", { class: "flujos-editor-campos" },
          h("label", { class: "campo" }, "Nombre", nombre),
          h("label", { class: "campo" }, "Descripción (opcional)", descripcion)),
        h("div", { class: "flujos-bloque" },
          h("h3", { class: "flujos-bloque-titulo", texto: "Forma de trabajar" }),
          selectorModo),
        h("div", { class: "flujos-builder" },
          h("div", { class: "flujos-builder-col" },
            h("div", { class: "fila separada" },
              h("h3", { class: "flujos-bloque-titulo", texto: `Catálogo (${titulos.length})` })),
            filtro,
            chipsFamilia,
            listaCatalogo),
          h("div", { class: "flujos-builder-col" },
            h("div", { class: "fila separada" },
              h("h3", { class: "flujos-bloque-titulo", texto: flujo.modo === "secuencia" ? "Recorrido (arrastra o usa ↑ ↓)" : "Recorrido del flujo" }),
              cuentaRecorrido),
            zonaRecorrido))));
    nombre.focus();
  }

  function pintarDerecha() {
    if (panelModo === "editar") {
      pintarEditorEnLinea(borrador?.g || null, borrador?.modo || null);
      return;
    }
    if (!guardados.length || panelModo === "plantillas") {
      pintarPlantillas();
      return;
    }
    const g = guardados.find((x) => x.id === estado.seleccionado) || guardados[0];
    if (g) estado.seleccionado = g.id;
    pintarDetalle(g);
  }

  buscador.addEventListener("input", () => { estado.texto = buscador.value; pintarFiltros(); pintarLista(); });
  orden.addEventListener("change", () => { estado.orden = orden.value; guardarPreferencia("orden", orden.value); pintarLista(); });

  pintarFiltros();
  pintarLista();
  pintarDerecha();

  cuerpo = h("div", { class: `flujos-workspace${estado.listaColapsada ? " lista-colapsada" : ""}` },
    h("aside", { class: "flujos-lista-panel", "aria-label": "Lista de flujos" },
      barraFiltros,
      listaNodo),
    derechaNodo);

  return h("div", { class: "vista-flujos" }, barraSuperior, cuerpo);
}

// Aplicar: elegir proyectos viendo antes qué cambiará en cada uno.
async function aplicar(g, titulos) {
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
async function desdeProyecto() {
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
