// Tarjeta compacta de proyecto (Inicio) y utilidades de estado.

import { h, boton, insignia } from "../ui.js";
import { MODOS } from "../flujo.js";

const detalleSistemas = (p) => [p.sistemas.length ? `${p.sistemas.length} sistema(s)` : "Sin sistemas instalados",
  p.modo ? ` · ${MODOS[p.modo]?.titulo || p.modo}` : ""];

export function estadoProyecto(p) {
  if (!p.existe) return insignia("carpeta no encontrada", "mal");
  if (p.alterados) return insignia(`${p.alterados} alterado(s)`, "mal");
  if (p.actualizables) return insignia(`${p.actualizables} actualización(es)`, "aviso");
  if (!p.sistemas.length) return insignia("sin sistemas");
  return insignia("al día", "bien");
}

export function tarjetaProyecto(p, ir, alQuitar) {
  const abrir = () => ir("proyecto", { ruta: p.ruta });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("div", {}, h("h3", { texto: p.nombre }), h("div", { class: "tenue", texto: p.grupo })), estadoProyecto(p)),
    h("div", { class: "tenue" }, detalleSistemas(p)),
    h("div", { class: "acciones" }, p.existe ? boton("Abrir", abrir, { clase: "primario pequeno" }) : null,
      alQuitar ? boton("Quitar de la lista", alQuitar, { clase: "fantasma pequeno" }) : null));
}

export function monograma(nombre) {
  const ruido = /^(cli|code|vs|code\)?|\(vs)$/i;
  const partes = String(nombre || "").trim().split(/[\s/]+/).filter(Boolean);
  const utiles = partes.filter((p) => !ruido.test(p.replace(/[()]/g, "")));
  const base = utiles.length ? utiles : partes;
  if (!base.length) return "?";
  if (base.length === 1) return base[0].slice(0, 2).toUpperCase();
  return (base[0][0] + base[1][0]).toUpperCase();
}