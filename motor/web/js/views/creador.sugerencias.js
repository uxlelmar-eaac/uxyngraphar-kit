import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, insignia } from "../ui.js";
import { filtrarPropuestasPendientes, vistaDiferencias } from "./creador.ia.js";

const SITUACION = {
  ya_aplicado: ["ya aplicado", "bien", "El sistema ya tiene este contenido: basta con descartarlo."],
  desfasado: ["cambió después", "mal", "Este archivo cambió después de la sugerencia: si la aceptas, se pierden esos cambios."],
};

const pendientesDe = (p) => (p.archivos || []).filter((a) => String(a.estado || "").toLowerCase() === "pendiente");

export function avisoDesfasada(r, { aceptar, rechazar, alElegir }) {
  const rutas = r.rutas || [];
  const resto = aceptar.filter((x) => !rutas.includes(x));
  return h("div", { class: "pila banda aviso", role: "alert" },
    h("b", { texto: "Algunos archivos cambiaron después de esta sugerencia" }),
    h("p", { texto: `${rutas.join(", ")}: si la aceptas igualmente, esos cambios posteriores se sustituyen por los de la sugerencia.` }),
    h("div", { class: "fila" },
      boton("Aceptar igualmente (sobrescribe)", () => alElegir({ aceptar, rechazar, forzar: true }), { clase: "pequeno peligro" }),
      resto.length ? boton(`Aceptar solo ${resto.length === 1 ? "el que no choca" : `los ${resto.length} que no chocan`}`,
        () => alElegir({ aceptar: resto, rechazar: [...rechazar, ...rutas] }), { clase: "pequeno primario" }) : null,
      boton("Descartar los que chocan", () => alElegir({ aceptar: resto, rechazar: [...rechazar, ...rutas] }), { clase: "pequeno" }),
      boton("Cancelar", () => alElegir(null), { clase: "pequeno fantasma" })));
}

export function tarjetaPropuesta(slug, p, alDecidir, { alAbrirEnEditor } = {}) {
  const pendientes = pendientesDe(p);
  const casillas = pendientes.map((a) => h("input", {
    type: "checkbox", checked: a.situacion !== "ya_aplicado", value: a.ruta, "aria-label": `Aceptar ${a.ruta}`,
  }));
  const zona = h("div", { class: "pila" });
  async function enviarDecision({ aceptar, rechazar, forzar = false }) {
    const r = await enviar("/api/agente/decidir", { slug, propuesta: p.id, aceptar, rechazar, ...(forzar ? { forzar: true } : {}) });
    if (r.desfasada) {
      vaciar(zona, avisoDesfasada(r, {
        aceptar, rechazar,
        alElegir: (eleccion) => {
          if (!eleccion) return vaciar(zona);
          return enviarDecision(eleccion).catch((e) => avisar(e.message || String(e), "mal"));
        },
      }));
      return;
    }
    if (r.conflicto) {
      vaciar(zona, conflicto(r, (c) => sincronizarBorrador("bajar", slug, zona, alDecidir, c)));
      return;
    }
    avisar(aceptar.length ? `Cambios aceptados (${aceptar.length})${rechazar.length ? `, descartados ${rechazar.length}` : ""}` : "Sugerencia descartada");
    if (alDecidir) await alDecidir();
  }
  async function decidir(aceptarMarcados) {
    const marcados = casillas.filter((c) => c.checked).map((c) => c.value);
    const todas = pendientes.map((a) => a.ruta);
    const aceptar = aceptarMarcados ? marcados : [];
    const rechazar = aceptarMarcados ? todas.filter((r) => !marcados.includes(r)) : todas;
    await enviarDecision({ aceptar, rechazar });
  }
  function editarArchivo(a) {
    if (a.despues === null) return;
    const area = h("textarea", { class: "codigo", rows: 12, "aria-label": `Corregir ${a.ruta}` });
    area.value = a.despues || "";
    vaciar(zona,
      h("p", { class: "tenue", texto: `Corrige ${a.ruta} y guarda. Luego acepta la sugerencia.` }),
      area,
      h("div", { class: "fila" },
        boton("Guardar corrección", async () => {
          await enviar("/api/agente/corregir", { slug, propuesta: p.id, ruta: a.ruta, contenido: area.value });
          a.despues = area.value;
          avisar("Corrección guardada.");
          vaciar(zona);
        }, { clase: "pequeno primario" }),
        boton("Cancelar", () => vaciar(zona), { clase: "pequeno" })));
  }
  return h("article", { class: "propuesta pila", "aria-label": p.titulo || "Sugerencia" },
    h("div", { class: "fila separada" },
      h("b", { texto: p.titulo || "Sugerencia" }),
      insignia(pendientes.length ? "por revisar" : (p.estado || "").toLowerCase(), pendientes.length ? "nota" : "")),
    p.resumen ? h("p", { class: "tenue", texto: p.resumen }) : null,
    pendientes.map((a, i) => {
      const s = SITUACION[a.situacion];
      return h("details", { open: pendientes.length === 1 },
        h("summary", {}, casillas[i], ` ${a.ruta}${a.despues === null ? " (borrar)" : a.antes === null ? " (nuevo)" : ""} `,
          s ? insignia(s[0], s[1]) : null),
        s ? h("p", { class: "tenue", texto: s[2] }) : null,
        vistaDiferencias(a.antes || "", a.despues || ""),
        h("div", { class: "fila" },
          a.despues !== null ? boton("Corregir", () => editarArchivo(a), { clase: "pequeno" }) : null,
          alAbrirEnEditor ? boton("Abrir en el editor", () => alAbrirEnEditor(a, p), { clase: "pequeno", icono: "editar" }) : null));
    }),
    pendientes.length ? h("div", { class: "fila" },
      boton("Aceptar marcados", () => decidir(true), { clase: "pequeno primario", icono: "check" }),
      boton("Descartar sugerencia", () => decidir(false), { clase: "pequeno" })) : null,
    zona);
}

export async function decidirTodas(slug, propuestas, modo) {
  let aceptados = 0;
  let descartados = 0;
  const chocan = [];
  // De la más antigua a la más reciente: lo último que propuso uxyn es lo que queda.
  for (const p of [...propuestas].sort((x, y) => Number(x.id) - Number(y.id))) {
    const pend = pendientesDe(p);
    const yaAplicados = pend.filter((a) => a.situacion === "ya_aplicado").map((a) => a.ruta);
    let aceptar = [];
    let rechazar = [];
    if (modo === "rechazar") rechazar = pend.map((a) => a.ruta);
    else if (modo === "obsoletas") rechazar = yaAplicados;
    else { rechazar = yaAplicados; aceptar = pend.map((a) => a.ruta).filter((r) => !yaAplicados.includes(r)); }
    if (!aceptar.length && !rechazar.length) continue;
    let r = await enviar("/api/agente/decidir", { slug, propuesta: p.id, aceptar, rechazar });
    if (r.desfasada) {
      // Los que chocan quedan pendientes (la persona decide en su tarjeta); lo demás se aplica.
      chocan.push(...(r.rutas || []));
      aceptar = aceptar.filter((x) => !(r.rutas || []).includes(x));
      if (!aceptar.length && !rechazar.length) continue;
      r = await enviar("/api/agente/decidir", { slug, propuesta: p.id, aceptar, rechazar });
      if (r.desfasada) { chocan.push(...aceptar); continue; }
    }
    aceptados += aceptar.length;
    descartados += rechazar.length;
  }
  return { aceptados, descartados, chocan: [...new Set(chocan)] };
}

export function panelSugerencias(slug, { alCambiar, alAbrirEnEditor, soloWeb = false } = {}) {
  const nodo = h("section", { class: "sugerencias-panel", "aria-label": "Por revisar", hidden: true });
  let plegado = false;
  async function refrescar() {
    if (!slug) {
      nodo.hidden = true;
      vaciar(nodo);
      return [];
    }
    let todas = [];
    try {
      todas = await obtener("/api/agente/propuestas", { slug });
    } catch {
      nodo.hidden = true;
      return [];
    }
    const pendientes = filtrarPropuestasPendientes(todas);
    if (!pendientes.length) {
      nodo.hidden = true;
      vaciar(nodo);
      return [];
    }
    nodo.hidden = false;
    const archivos = pendientes.flatMap(pendientesDe);
    const obsoletas = archivos.filter((a) => a.situacion === "ya_aplicado").length;
    const tras = async () => { await refrescar(); if (alCambiar) await alCambiar(); };
    async function enBloque(modo) {
      const r = await decidirTodas(slug, pendientes, modo);
      avisar([r.aceptados ? `aceptados ${r.aceptados}` : "", r.descartados ? `descartados ${r.descartados}` : "",
        r.chocan.length ? `${r.chocan.length} cambiaron después y siguen por revisar (${r.chocan.join(", ")})` : ""]
        .filter(Boolean).join(" · ") || "Nada que cambiar", r.chocan.length ? "mal" : "");
      await tras();
    }
    const lista = h("div", { class: "pila", hidden: plegado },
      ...pendientes.map((p) => tarjetaPropuesta(slug, p, tras, { alAbrirEnEditor })));
    const plegar = h("button", { type: "button", class: "boton pequeno fantasma", "aria-expanded": String(!plegado), texto: plegado ? "Mostrar" : "Ocultar" });
    plegar.addEventListener("click", () => {
      plegado = !plegado;
      lista.hidden = plegado;
      plegar.textContent = plegado ? "Mostrar" : "Ocultar";
      plegar.setAttribute("aria-expanded", String(!plegado));
    });
    vaciar(nodo,
      h("div", { class: "sugerencias-cabecera" },
        h("h3", { texto: "Por revisar" }),
        insignia(String(pendientes.length), "nota"),
        h("span", { class: "espacio" }),
        plegar),
      h("p", { class: "tenue", texto: "uxyn dejó cambios. Puedes aceptarlos, corregirlos o descartarlos cuando quieras: mientras tanto sigues pudiendo editar tus archivos y hablar con uxyn." }),
      soloWeb ? h("p", { class: "tenue", texto: "Este sistema está solo en la web: lo que aceptes se aplica allí y se trae a este equipo." }) : null,
      h("div", { class: "fila" },
        boton("Aceptar todo", () => enBloque("aceptar"), { clase: "pequeno primario", icono: "check" }),
        boton("Descartar todo", () => enBloque("rechazar"), { clase: "pequeno" }),
        obsoletas ? boton(`Descartar lo ya aplicado (${obsoletas})`, () => enBloque("obsoletas"), { clase: "pequeno" }) : null),
      lista);
    return pendientes;
  }
  return { nodo, refrescar };
}

