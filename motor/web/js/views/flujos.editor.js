// Editor en línea de un flujo (panel derecho).

import { enviar } from "../api.js";
import { h, vaciar, boton, avisar, icono } from "../ui.js";
import { iconoFlujo, MODOS, FLUJO_VACIO } from "../flujo.js";
import { FAMILIAS, estado, sistemasTexto } from "./flujos.preferencias.js";

export function pintarEditorEnLinea(ctx, g, modoInicial) {
  const { derechaNodo, titulos, metaSistema, guardados, cancelarEdicion, recargar } = ctx;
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
  if (flujo.trabajar_con) elegidos.add(flujo.trabajar_con);
  flujo.secuencia.forEach((id) => elegidos.add(id));
  flujo.leer_por_defecto.forEach((id) => elegidos.add(id));

  const selectorModo = h("div", { class: "flujos-modos-fila", role: "radiogroup", "aria-label": "Forma de trabajar" });
  const zonaRecorrido = h("div", { class: "flujos-builder-recorrido" });
  const cuentaRecorrido = h("span", { class: "insignia acento" });

  const familias = [...new Set(titulos.map((t) => t.familia).filter(Boolean))].sort();
  let familia = "";
  const filtro = h("input", { type: "search", class: "flujos-cat-buscar", placeholder: "Buscar sistema para añadir…", "aria-label": "Buscar sistemas" });
  const chipsFamilia = h("div", { class: "proyectos-pildoras" });
  const listaCatalogo = h("div", { class: "flujos-catalogo-lista", role: "list" });

  function sincronizarFlujoAlCambiarModo(nuevoModo) {
    flujo.modo = nuevoModo;
    const todos = [...elegidos];
    if (nuevoModo === "secuencia") {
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
            boton("Cancelar", cancelarEdicion, { clase: "fantasma pequeno" }),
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