import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

export const PREFERENCIAS = "uxyn-mis-sistemas";

export const RAIZ = "_raiz";

export const TODOS = "_todos";

export const PAPELERA = "_papelera";

export const sinTildes = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");

export const slugDe = (titulo) => sinTildes(titulo).toLowerCase().replace(/[^a-z]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-+$/, "");

export const porTitulo = (a, b) => a.titulo.localeCompare(b.titulo, "es", { sensitivity: "base" });

export function leerPreferencias() {
  try { return JSON.parse(localStorage.getItem(PREFERENCIAS)) || {}; } catch { return {}; }
}

export function guardarPreferencias(p) {
  try { localStorage.setItem(PREFERENCIAS, JSON.stringify(p)); } catch { /* sin almacenamiento: no se recuerda */ }
}

export const botonIcono = (nombre, etiqueta, accion) => {
  const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono", "aria-label": etiqueta, title: etiqueta, "aria-haspopup": "menu" }, icono(nombre));
  b.addEventListener("click", (e) => { e.stopPropagation(); accion(b); });
  return b;
};

export async function eliminarSistemas(sistemas, { instaladoEn = () => [], web = [], alCambiar = async () => {} } = {}) {
  if (!sistemas.length) return null;
  const filas = sistemas.map((s) => {
    const donde = instaladoEn(s.id);
    const b = (web || []).find((x) => x.slug === s.id);
    return h("li", {}, h("div", {}, h("b", { texto: s.titulo }), " ", h("code", { texto: s.id })),
      donde.length ? h("div", { class: "aviso-linea", texto: `Instalado en ${donde.join(", ")}: esos proyectos lo conservan.` }) : null,
      b ? h("div", { class: "aviso-linea", texto: `Tiene borrador en la web${b.version_publicada || b.publicado ? " y está publicado en el Mercado" : ""}: allí sigue igual.` }) : null);
  });
  const ok = await dialogo({ titulo: sistemas.length === 1 ? `¿Eliminar «${sistemas[0].titulo}»?` : `¿Eliminar ${sistemas.length} sistemas?`,
    contenido: h("div", { class: "pila" }, h("ul", { class: "lista eliminar-lista" }, filas),
      h("p", { texto: "Se mueve a la papelera de este equipo y puedes recuperarlo. No se borra nada del servidor: tu borrador web y lo publicado siguen igual." })),
    acciones: [{ texto: "Mover a la papelera", clase: "peligro lleno", accion: () => true }] });
  if (!ok) return null;
  const hechos = await enviar("/api/mis-sistemas/eliminar", { ids: sistemas.map((s) => s.id) });
  await alCambiar();
  avisarConAccion(hechos.length === 1 ? `«${hechos[0].titulo}» está en la papelera` : `${hechos.length} sistemas en la papelera`, "Deshacer", async () => {
    for (const x of hechos) await enviar("/api/mis-sistemas/restaurar", { entrada: x.entrada });
    await alCambiar();
    avisar(hechos.length === 1 ? `«${hechos[0].titulo}» restaurado` : `${hechos.length} sistemas restaurados`);
  });
  return hechos;
}
