// "To review" panel: uxyn suggestions as cards with diffs, per-file decisions and bulk actions.

import { obtener, enviar } from "../api.js";
import { h, clear, button, badge, notify } from "../ui.js";
import { filtrarPropuestasPendientes, vistaDiferencias } from "./creator.ai.js";
import { conflicto, sincronizarBorrador } from "./creator.sync.js";
import { t } from "../i18n/index.js";

const SITUACION = {
  ya_aplicado: ["csg.already", "bien", "csg.already_text"],
  desfasado: ["csg.changed", "mal", "csg.changed_text"],
};

const pendientesDe = (p) => (p.archivos || []).filter((a) => String(a.estado || "").toLowerCase() === "pendiente");

export function avisoDesfasada(r, { aceptar, rechazar, alElegir }) {
  const rutas = r.rutas || [];
  const resto = aceptar.filter((x) => !rutas.includes(x));
  return h("div", { class: "pila banda aviso", role: "alert" },
    h("b", { text: t("csg.stale_title") }),
    h("p", { text: t("csg.stale_text", { list: rutas.join(", ") }) }),
    h("div", { class: "fila" },
      button(t("csg.accept_anyway"), () => alElegir({ aceptar, rechazar, forzar: true }), { class: "pequeno peligro" }),
      resto.length ? button(t("csg.accept_nonclash", { count: resto.length }),
        () => alElegir({ aceptar: resto, rechazar: [...rechazar, ...rutas] }), { class: "pequeno primario" }) : null,
      button(t("csg.discard_clashing"), () => alElegir({ aceptar: resto, rechazar: [...rechazar, ...rutas] }), { class: "pequeno" }),
      button(t("common.cancel"), () => alElegir(null), { class: "pequeno fantasma" })));
}

export function tarjetaPropuesta(slug, p, alDecidir, { alAbrirEnEditor } = {}) {
  const pendientes = pendientesDe(p);
  const casillas = pendientes.map((a) => h("input", {
    type: "checkbox", checked: a.situacion !== "ya_aplicado", value: a.ruta, "aria-label": t("csg.accept_aria", { rel: a.ruta }),
  }));
  const zona = h("div", { class: "pila" });
  async function enviarDecision({ aceptar, rechazar, forzar = false }) {
    const r = await enviar("/api/agent/decide", { slug, propuesta: p.id, aceptar, rechazar, ...(forzar ? { forzar: true } : {}) });
    if (r.desfasada) {
      clear(zona, avisoDesfasada(r, {
        aceptar, rechazar,
        alElegir: (eleccion) => {
          if (!eleccion) return clear(zona);
          return enviarDecision(eleccion).catch((e) => notify(e.message || String(e), "mal"));
        },
      }));
      return;
    }
    if (r.conflicto) {
      clear(zona, conflicto(r, (c) => sincronizarBorrador("bajar", slug, zona, alDecidir, c)));
      return;
    }
    notify(aceptar.length ? t("csg.accepted", { accepted: aceptar.length, rejected: rechazar.length }) : t("csg.discarded"));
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
    const area = h("textarea", { class: "codigo", rows: 12, "aria-label": t("csg.fix_aria", { rel: a.ruta }) });
    area.value = a.despues || "";
    clear(zona,
      h("p", { class: "tenue", text: t("csg.fix_hint", { rel: a.ruta }) }),
      area,
      h("div", { class: "fila" },
        button(t("csg.save_fix"), async () => {
          await enviar("/api/agent/fix", { slug, propuesta: p.id, ruta: a.ruta, contenido: area.value });
          a.despues = area.value;
          notify(t("csg.fix_saved"));
          clear(zona);
        }, { class: "pequeno primario" }),
        button(t("common.cancel"), () => clear(zona), { class: "pequeno" })));
  }
  return h("article", { class: "propuesta pila", "aria-label": p.titulo || t("csg.title") },
    h("div", { class: "fila separada" },
      h("b", { text: p.titulo || t("csg.title") }),
      badge(pendientes.length ? t("cs.labels.por_revisar") : (p.estado || "").toLowerCase(), pendientes.length ? "nota" : "")),
    p.resumen ? h("p", { class: "tenue", text: p.resumen }) : null,
    pendientes.map((a, i) => {
      const s = SITUACION[a.situacion];
      return h("details", { open: pendientes.length === 1 },
        h("summary", {}, casillas[i], ` ${a.ruta}${a.despues === null ? ` ${t("csg.delete_tag")}` : a.antes === null ? ` ${t("csg.new_tag")}` : ""} `,
          s ? badge(t(s[0]), s[1]) : null),
        s ? h("p", { class: "tenue", text: t(s[2]) }) : null,
        vistaDiferencias(a.antes || "", a.despues || ""),
        h("div", { class: "fila" },
          a.despues !== null ? button(t("csg.fix"), () => editarArchivo(a), { class: "pequeno" }) : null,
          alAbrirEnEditor ? button(t("csg.open_editor"), () => alAbrirEnEditor(a, p), { class: "pequeno", icono: "editar" }) : null));
    }),
    pendientes.length ? h("div", { class: "fila" },
      button(t("csg.accept_marked"), () => decidir(true), { class: "pequeno primario", icono: "check" }),
      button(t("csg.discard_suggestion"), () => decidir(false), { class: "pequeno" })) : null,
    zona);
}

export async function decidirTodas(slug, propuestas, modo) {
  let aceptados = 0;
  let descartados = 0;
  const chocan = [];
  // From the oldest to the newest: what uxyn proposed last is what remains.
  for (const p of [...propuestas].sort((x, y) => Number(x.id) - Number(y.id))) {
    const pend = pendientesDe(p);
    const yaAplicados = pend.filter((a) => a.situacion === "ya_aplicado").map((a) => a.ruta);
    let aceptar = [];
    let rechazar = [];
    if (modo === "rechazar") rechazar = pend.map((a) => a.ruta);
    else if (modo === "obsoletas") rechazar = yaAplicados;
    else { rechazar = yaAplicados; aceptar = pend.map((a) => a.ruta).filter((r) => !yaAplicados.includes(r)); }
    if (!aceptar.length && !rechazar.length) continue;
    let r = await enviar("/api/agent/decide", { slug, propuesta: p.id, aceptar, rechazar });
    if (r.desfasada) {
      // The clashing ones stay pending (the person decides in their card); the rest is applied.
      chocan.push(...(r.rutas || []));
      aceptar = aceptar.filter((x) => !(r.rutas || []).includes(x));
      if (!aceptar.length && !rechazar.length) continue;
      r = await enviar("/api/agent/decide", { slug, propuesta: p.id, aceptar, rechazar });
      if (r.desfasada) { chocan.push(...aceptar); continue; }
    }
    aceptados += aceptar.length;
    descartados += rechazar.length;
  }
  return { aceptados, descartados, chocan: [...new Set(chocan)] };
}

export function panelSugerencias(slug, { alCambiar, alAbrirEnEditor, soloWeb = false } = {}) {
  const nodo = h("section", { class: "sugerencias-panel", "aria-label": t("cs.labels.por_revisar"), hidden: true });
  let plegado = false;
  async function refrescar() {
    if (!slug) {
      nodo.hidden = true;
      clear(nodo);
      return [];
    }
    let todas = [];
    try {
      todas = await obtener("/api/agent/proposals", { slug });
    } catch {
      nodo.hidden = true;
      return [];
    }
    const pendientes = filtrarPropuestasPendientes(todas);
    if (!pendientes.length) {
      nodo.hidden = true;
      clear(nodo);
      return [];
    }
    nodo.hidden = false;
    const archivos = pendientes.flatMap(pendientesDe);
    const obsoletas = archivos.filter((a) => a.situacion === "ya_aplicado").length;
    const tras = async () => { await refrescar(); if (alCambiar) await alCambiar(); };
    async function enBloque(modo) {
      const r = await decidirTodas(slug, pendientes, modo);
      notify([r.aceptados ? t("csg.bulk_accepted", { count: r.aceptados }) : "", r.descartados ? t("csg.bulk_discarded", { count: r.descartados }) : "",
        r.chocan.length ? t("csg.bulk_clash", { count: r.chocan.length, list: r.chocan.join(", ") }) : ""]
        .filter(Boolean).join(" \u00B7 ") || t("csg.bulk_nothing"), r.chocan.length ? "mal" : "");
      await tras();
    }
    const lista = h("div", { class: "pila", hidden: plegado },
      ...pendientes.map((p) => tarjetaPropuesta(slug, p, tras, { alAbrirEnEditor })));
    const plegar = h("button", { type: "button", class: "boton pequeno fantasma", "aria-expanded": String(!plegado), text: plegado ? t("csg.show") : t("csg.hide") });
    plegar.addEventListener("click", () => {
      plegado = !plegado;
      lista.hidden = plegado;
      plegar.textContent = plegado ? t("csg.show") : t("csg.hide");
      plegar.setAttribute("aria-expanded", String(!plegado));
    });
    clear(nodo,
      h("div", { class: "sugerencias-cabecera" },
        h("h3", { text: t("cs.labels.por_revisar") }),
        badge(String(pendientes.length), "nota"),
        h("span", { class: "espacio" }),
        plegar),
      h("p", { class: "tenue", text: t("csg.intro") }),
      soloWeb ? h("p", { class: "tenue", text: t("csg.web_only") }) : null,
      h("div", { class: "fila" },
        button(t("csg.accept_all"), () => enBloque("aceptar"), { class: "pequeno primario", icono: "check" }),
        button(t("csg.discard_all"), () => enBloque("rechazar"), { class: "pequeno" }),
        obsoletas ? button(t("csg.discard_applied", { count: obsoletas }), () => enBloque("obsoletas"), { class: "pequeno" }) : null),
      lista);
    return pendientes;
  }
  return { nodo, refrescar };
}
