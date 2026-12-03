// Acciones por sistema y menús de opciones.

import { obtener, enviar } from "../api.js";
import { h, boton, avisar, avisarConAccion, dialogo } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";
import { slugDe } from "./mis-sistemas.prefs.js";
import { eliminarSistemas } from "./mis-sistemas.eliminar.js";

export function crearAccionesMisSistemas(ctx) {
  const {
    datos, proyectos, setProyectos, recargar, pintar, elegidos,
    instaladoEn, consultarBorradores, ir,
    moverDialogo,
  } = ctx;

  function campoIdDesdeTitulo(tituloInicial, idInicial) {
    const titulo = h("input", { type: "text", value: tituloInicial, placeholder: "Por ejemplo: Revisión de diseño", "aria-label": "Título" });
    const id = h("input", { type: "text", value: idInicial, spellcheck: false, "aria-label": "Id", class: "mono" });
    let tocado = false;
    id.addEventListener("input", () => { tocado = true; });
    titulo.addEventListener("input", () => { if (!tocado) id.value = slugDe(titulo.value); });
    return { titulo, id };
  }

  const editarEnEditor = (id) => ir("editor", { sistema: id });

  async function traer(s) {
    const r = await enviar("/api/creador/bajar", { slug: s.id });
    if (r?.conflicto) { editarEnEditor(s.id); return; }
    await recargar();
    avisarConAccion(`«${s.titulo}» está ahora en este equipo`, "Abrir en Editor", () => editarEnEditor(s.id));
  }
  async function restaurar(s) {
    await enviar("/api/mis-sistemas/restaurar", { entrada: s.entrada });
    await recargar();
    avisar(`«${s.titulo}» restaurado de la papelera`);
  }

  async function duplicar(s) {
    const c = campoIdDesdeTitulo("", "");
    const r = await dialogo({ titulo: `Duplicar «${s.titulo}»`, contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "La copia tiene otro id y prefijos de fichas nuevos; queda justo detrás del original, en su misma carpeta." }),
      h("label", { class: "campo" }, "Título de la copia", c.titulo),
      h("label", { class: "campo" }, "Id (se escribe solo a partir del título)", c.id),
      h("p", { class: "tenue", texto: "El título son las palabras del id con tildes y mayúscula inicial (de 2 a 5 palabras, sin números)." })),
      acciones: [{ texto: "Duplicar", clase: "primario", accion: () => enviar("/api/mis-sistemas/duplicar", { id: s.id, nuevo_id: c.id.value.trim(), titulo: c.titulo.value.trim() }) }] });
    if (!r) return;
    await recargar();
    avisar(`Copia creada: ${r.id}${r.frases_quitadas?.length ? ` (sin las frases «${r.frases_quitadas.join("», «")}», que chocarían)` : ""}`);
  }

  async function renombrar(s) {
    const c = campoIdDesdeTitulo(s.titulo, s.id);
    const donde = instaladoEn(s.id);
    const r = await dialogo({ titulo: `Cambiar el nombre de «${s.titulo}»`, contenido: h("div", { class: "pila" },
      h("label", { class: "campo" }, "Título", c.titulo),
      h("label", { class: "campo" }, "Id", c.id),
      h("p", { class: "tenue", texto: "El título son las palabras del id: con el mismo id solo cambian tildes y mayúsculas. Para otro nombre cambia también el id." }),
      h("div", { class: "banda aviso", texto: "Al cambiar el id se crea el sistema con el id nuevo (mismos prefijos y frases) y el anterior va a la papelera, recuperable. "
        + (donde.length ? `Los proyectos donde está instalado (${donde.join(", ")}) siguen con el id anterior hasta que instales el nuevo. ` : "")
        + "Un borrador web o lo publicado no cambian de nombre." })),
      acciones: [{ texto: "Guardar", clase: "primario", accion: () => enviar("/api/mis-sistemas/renombrar", { id: s.id, titulo: c.titulo.value.trim(), nuevo_id: c.id.value.trim() }) }] });
    if (!r) return;
    await recargar();
    if (r.anterior) {
      avisarConAccion(`Ahora es ${r.id}; el anterior está en la papelera`, "Deshacer", async () => {
        await enviar("/api/mis-sistemas/eliminar", { ids: [r.id] });
        await enviar("/api/mis-sistemas/restaurar", { entrada: r.anterior.entrada });
        await recargar();
        avisar(`De vuelta como ${r.anterior.id}`);
      });
    } else avisar("Título cambiado");
  }

  async function archivar(ids, si) {
    await enviar("/api/mis-sistemas/archivar", { ids, archivar: si });
    await recargar();
    avisarConAccion(si ? `${ids.length === 1 ? `«${ids[0]}»` : `${ids.length} sistemas`} archivado(s): ya no salen en Sistemas` : "De vuelta en Sistemas",
      "Deshacer", async () => { await enviar("/api/mis-sistemas/archivar", { ids, archivar: !si }); await recargar(); });
  }
  async function eliminar(ids) {
    const sistemas = ids.map((id) => datos.sistemas.find((s) => s.id === id)).filter((s) => s && s.estado === "local");
    if (!sistemas.length) { avisar("Solo se pueden eliminar sistemas que están en este equipo.", "mal"); return; }
    const hechos = await eliminarSistemas(sistemas, { instaladoEn, web: await consultarBorradores(), alCambiar: recargar });
    if (hechos) for (const id of ids) elegidos.delete(id);
  }

  const accionPrincipal = (s) => (s.estado === "web"
    ? boton("Traer a este equipo", () => traer(s).catch((e) => avisar(e.message, "mal")), { clase: "primario pequeno", icono: "descargar" })
    : s.estado === "papelera"
      ? boton("Restaurar", () => restaurar(s).catch((e) => avisar(e.message, "mal")), { clase: "primario pequeno", icono: "deshacer" })
      : boton("Abrir en Editor", () => editarEnEditor(s.id), { clase: "primario pequeno", icono: "editar" }));

  const opcionesSistema = (s) => s.estado !== "local" ? [
    s.estado === "web"
      ? { texto: "Traer a este equipo", icono: "descargar", accion: () => traer(s).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Restaurar de la papelera", icono: "deshacer", accion: () => restaurar(s).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Mover a…", icono: "carpeta", accion: () => moverDialogo([s.id]) },
    s.archivado
      ? { texto: "Volver a Sistemas", icono: "deshacer", accion: () => archivar([s.id], false).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Archivar (ocultar de Sistemas)", icono: "lista", accion: () => archivar([s.id], true).catch((e) => avisar(e.message, "mal")) },
  ] : [
    { texto: "Abrir en Editor", icono: "editar", accion: () => editarEnEditor(s.id) },
    { texto: "Revisar (notas)", icono: "lista", accion: () => ir("editor", { sistema: s.id, vista: "revisar" }) },
    { texto: "Instalar en un proyecto…", icono: "proyectos", accion: async () => { await instalarEnProyecto(s.id, s.titulo); setProyectos(await obtener("/api/proyectos").catch(() => proyectos)); pintar(); } },
    { texto: "Descargar como zip", icono: "descargar", accion: () => descargarZipSistema(s.id).catch((e) => avisar(e.message, "mal")) },
    { texto: "Respaldo en GitHub…", icono: "subir", accion: () => dialogoGithubSistema(s.id, s.titulo).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Mover a…", icono: "carpeta", accion: () => moverDialogo([s.id]) },
    { texto: "Duplicar…", icono: "copiar", accion: () => duplicar(s).catch((e) => avisar(e.message, "mal")) },
    { texto: "Cambiar el nombre…", icono: "editar", accion: () => renombrar(s).catch((e) => avisar(e.message, "mal")) },
    s.archivado
      ? { texto: "Volver a Sistemas", icono: "deshacer", accion: () => archivar([s.id], false).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Archivar (ocultar de Sistemas)", icono: "lista", accion: () => archivar([s.id], true).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Eliminar…", icono: "basura", peligro: true, accion: () => eliminar([s.id]).catch((e) => avisar(e.message, "mal")) },
  ];

  return { accionPrincipal, opcionesSistema, eliminar, archivar, traer, editarEnEditor };
}

export function opcionesCarpeta(ctx, c) {
  const { nuevaCarpeta, renombrarCarpeta, moverCarpetaDialogo, borrarCarpeta } = ctx;
  return [
    { texto: "Nueva subcarpeta…", icono: "mas", accion: () => nuevaCarpeta(c.id) },
    { texto: "Cambiar el nombre…", icono: "editar", accion: () => renombrarCarpeta(c).catch((e) => avisar(e.message, "mal")) },
    { texto: "Mover a…", icono: "carpeta", accion: () => moverCarpetaDialogo(c).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Borrar la carpeta…", icono: "basura", peligro: true, accion: () => borrarCarpeta(c).catch((e) => avisar(e.message, "mal")) },
  ];
}