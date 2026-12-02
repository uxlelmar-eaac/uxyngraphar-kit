// Preferencias y utilidades compartidas de la vista Flujos.

export const FAMILIAS = {
  proceso: "Proceso", codigo: "Código", arquitectura: "Arquitectura", documentacion: "Documentación",
  seguridad: "Seguridad", producto: "Producto", plataforma: "Plataforma",
};

export const estado = {
  texto: "",
  modo: "",
  orden: leerPreferencia("orden", "nombre"),
  seleccionado: "",
  listaColapsada: leerPreferencia("lista-colapsada", "0") === "1",
};

export function leerPreferencia(clave, defecto) {
  try { return localStorage.getItem(`uxyn-flujos-${clave}`) || defecto; } catch { return defecto; }
}
export function guardarPreferencia(clave, valor) {
  try { localStorage.setItem(`uxyn-flujos-${clave}`, valor); } catch { /* */ }
}

export const sistemasTexto = (n) => `${n} sistema${n === 1 ? "" : "s"}`;
export const proyectosTexto = (n) => `${n} proyecto${n === 1 ? "" : "s"}`;

export const fecha = (texto) => {
  const [d] = String(texto || "").split(" ");
  const [a, m, dia] = d.split("-");
  return a && m && dia ? `${Number(dia)}/${Number(m)}/${a}` : texto;
};