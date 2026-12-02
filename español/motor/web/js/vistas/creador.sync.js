import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, insignia } from "../ui.js";
import { anotar } from "../registro.js";
import { cajaAgente, PREFIJO_CREAR } from "./creador-inicio.js";
import { pedidoParaUxyn } from "./anotaciones-texto.js";
import { PEDIDO_COMPLETAR, ayudaSinIA, capacidadesAgente, mensajeAgente, nuevoIdProgreso, trabajando } from "./agente-chat.js";
import { diferenciasLineas, filtrarPropuestasPendientes, selectorIA, textoMostrado, vistaDiferencias } from './creador.ia.js';
import { decidirTodas, panelSugerencias } from './creador.sugerencias.js';



export function conflicto(r, alElegir) {
  return h("div", { class: "pila" },
    h("div", { class: "banda aviso", texto: `«${r.slug}» cambió en la web (revisión ${r.revision_web}) y en este equipo. Elige qué versión conservar.` }),
    r.diferencias.map((d) => h("details", {}, h("summary", { texto: `${d.ruta} (${d.cambio})` }), h("pre", { class: "diferencias", texto: d.diff }))),
    h("div", { class: "fila" }, boton("Conservar la de la web", () => alElegir("web"), { clase: "pequeno" }),
      boton("Conservar la de este equipo", () => alElegir("local"), { clase: "pequeno" })));
}

export async function sincronizarBorrador(accion, slug, zona, alTerminar, conservar) {
  const r = await enviar(`/api/creador/${accion}`, { slug, ...(conservar ? { conservar } : {}) });
  if (r.conflicto) {
    vaciar(zona, conflicto(r, (c) => sincronizarBorrador(accion, slug, zona, alTerminar, c)));
    return;
  }
  vaciar(zona);
  avisar(accion === "subir" ? `Borrador «${slug}» guardado en la web` : r.accion === "al_dia" ? `«${slug}» ya estaba al día` : `«${slug}» está en tu catálogo local`);
  if (alTerminar) await alTerminar(r);
}

export async function tarjetaCreador({ alTraer } = {}) {
  const zona = h("div", { class: "pila" });
  const detalle = h("div", { class: "pila" });

  async function pintar() {
    const cuenta = await obtener("/api/cuenta");
    if (!cuenta || cuenta.tipo !== "sesion") {
      vaciar(zona, h("p", { class: "tenue", texto: "Inicia sesión en «Cuenta» para sincronizar borradores con la web." }));
      return;
    }
    let filas = [];
    try {
      filas = await obtener("/api/creador/borradores");
    } catch (e) {
      vaciar(zona, h("div", { class: "banda aviso", texto: `No se pudo consultar: ${e.message || e}` }));
      return;
    }
    vaciar(zona,
      h("p", { class: "tenue", texto: "Trae un borrador de la web a este equipo, o guarda aquí cambios en la web. En el Taller también puedes usar la barra de salida." }),
      filas.length ? h("ul", { class: "lista" }, filas.map((f) => h("li", { class: "fila separada" },
        h("span", {}, h("b", { texto: f.titulo || f.slug }), h("span", { class: "tenue", texto: ` ${f.slug}` })),
        h("span", { class: "fila" },
          f.en_equipo ? insignia(f.revision_equipo === f.revision ? "al día" : "aquí", "bien") : null,
          boton("Traer", () => sincronizarBorrador("bajar", f.slug, detalle, async (r) => { await pintar(); if (alTraer) await alTraer(r, f.slug); }), { clase: "pequeno" }),
          f.en_equipo ? boton("Subir", () => sincronizarBorrador("subir", f.slug, detalle, pintar), { clase: "pequeno" }) : null))))
        : h("p", { class: "tenue", texto: "No hay borradores en la web." }),
      detalle);
  }

  await pintar().catch((e) => vaciar(zona, h("div", { class: "banda aviso", texto: String(e.message || e) })));
  return h("div", { class: "pila" }, h("h3", { texto: "Borradores en la web" }), zona);
}

