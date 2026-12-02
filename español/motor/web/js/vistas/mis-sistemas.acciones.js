/** mis-sistemas.acciones */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

import * as _pre from "./mis-sistemas.pasos.js";
import { PREFERENCIAS, RAIZ, TODOS, PAPELERA, sinTildes, slugDe, porTitulo, leerPreferencias, guardarPreferencias, botonIcono, eliminarSistemas } from "./mis-sistemas.pasos.js";

export function instalar_acciones(s) {
  const _p = _pre;

async function consultarBorradores() {
    if (s.borradores) return s.borradores;
    try {
      const cuenta = await obtener("/api/cuenta");
      borradores = cuenta?.tipo === "sesion" ? await obtener("/api/creador/borradores") : [];
    } catch { borradores = []; }
    return s.borradores;
  }
  s.consultarBorradores = consultarBorradores;

async function eliminar(ids) {
    // Solo se elimina (a la papelera) lo que está en este equipo: un borrador web o algo ya en la papelera no.
    const sistemas = ids.map((id) => s.datos.sistemas.find((s) => s.id === id)).filter((s) => s && s.estado === "local");
    if (!sistemas.length) { avisar("Solo se pueden eliminar sistemas que están en este equipo.", "mal"); return; }
    const hechos = await eliminarSistemas(sistemas, { instaladoEn: s.instaladoEn, web: await s.consultarBorradores(), alCambiar: s.recargar });
    if (hechos) for (const id of ids) s.elegidos.delete(id);
  }
  s.eliminar = eliminar;

async function archivar(ids, si) {
    await enviar("/api/mis-sistemas/archivar", { ids, archivar: si });
    await s.recargar();
    avisarConAccion(si ? `${ids.length === 1 ? `«${ids[0]}»` : `${ids.length} sistemas`} archivado(s): ya no salen en el Taller` : "De vuelta en el Taller",
      "Deshacer", async () => { await enviar("/api/mis-sistemas/archivar", { ids, archivar: !si }); await s.recargar(); });
  }
  s.archivar = archivar;

function campoIdDesdeTitulo(tituloInicial, idInicial) {
    const titulo = h("input", { type: "text", value: tituloInicial, placeholder: "Por ejemplo: Revisión de diseño", "aria-label": "Título" });
    const id = h("input", { type: "text", value: idInicial, spellcheck: false, "aria-label": "Id", class: "mono" });
    let tocado = false;
    id.addEventListener("input", () => { tocado = true; });
    titulo.addEventListener("input", () => { if (!tocado) id.value = slugDe(titulo.value); });
    return { titulo, id };
  }
  s.campoIdDesdeTitulo = campoIdDesdeTitulo;

async function duplicar(s) {
    const c = s.campoIdDesdeTitulo("", "");
    const r = await dialogo({ titulo: `Duplicar «${s.titulo}»`, contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "La copia tiene otro id y prefijos de fichas nuevos; queda justo detrás del original, en su misma carpeta." }),
      h("label", { class: "campo" }, "Título de la copia", c.titulo),
      h("label", { class: "campo" }, "Id (se escribe solo a partir del título)", c.id),
      h("p", { class: "tenue", texto: "El título son las palabras del id con tildes y mayúscula inicial (de 2 a 5 palabras, sin números)." })),
    acciones: [{ texto: "Duplicar", clase: "primario", accion: () => enviar("/api/mis-sistemas/duplicar", { id: s.id, nuevo_id: c.id.value.trim(), titulo: c.titulo.value.trim() }) }] });
    if (!r) return;
    await s.recargar();
    avisar(`Copia creada: ${r.id}${r.frases_quitadas?.length ? ` (sin las frases «${r.frases_quitadas.join("», «")}», que chocarían)` : ""}`);
  }
  s.duplicar = duplicar;

async function renombrar(s) {
    const c = s.campoIdDesdeTitulo(s.titulo, s.id);
    const donde = s.instaladoEn(s.id);
    const r = await dialogo({ titulo: `Cambiar el nombre de «${s.titulo}»`, contenido: h("div", { class: "pila" },
      h("label", { class: "campo" }, "Título", c.titulo),
      h("label", { class: "campo" }, "Id", c.id),
      h("p", { class: "tenue", texto: "El título son las palabras del id: con el mismo id solo cambian tildes y mayúsculas. Para otro nombre cambia también el id." }),
      h("div", { class: "banda aviso", texto: "Al cambiar el id se crea el sistema con el id nuevo (mismos prefijos y frases) y el anterior va a la papelera, recuperable. "
        + (donde.length ? `Los proyectos donde está instalado (${donde.join(", ")}) siguen con el id anterior hasta que instales el nuevo. ` : "")
        + "Un borrador web o lo publicado no cambian de nombre." })),
    acciones: [{ texto: "Guardar", clase: "primario", accion: () => enviar("/api/mis-sistemas/renombrar", { id: s.id, titulo: c.titulo.value.trim(), nuevo_id: c.id.value.trim() }) }] });
    if (!r) return;
    await s.recargar();
    if (r.anterior) {
      avisarConAccion(`Ahora es ${r.id}; el anterior está en la papelera`, "Deshacer", async () => {
        await enviar("/api/mis-sistemas/eliminar", { ids: [r.id] });
        await enviar("/api/mis-sistemas/restaurar", { entrada: r.anterior.entrada });
        await s.recargar();
        avisar(`De vuelta como ${r.anterior.id}`);
      });
    } else avisar("Título cambiado");
  }
  s.renombrar = renombrar;

async function traer(s) {
    const r = await enviar("/api/creador/bajar", { slug: s.id });
    if (r?.conflicto) { s.ir("creador", { id: s.id }); return; }
    await s.recargar();
    avisarConAccion(`«${s.titulo}» está ahora en este equipo`, "Abrir en el Taller", () => s.ir("creador", { id: s.id }));
  }
  s.traer = traer;

async function restaurar(s) {
    await enviar("/api/mis-sistemas/restaurar", { entrada: s.entrada });
    await s.recargar();
    avisar(`«${s.titulo}» restaurado de la papelera`);
  }
  s.restaurar = restaurar;

const accionPrincipal = (s) => (s.estado === "web"
    ? boton("Traer para editar", () => s.traer(s).catch((e) => avisar(e.message, "mal")), { clase: "primario pequeno", icono: "descargar" })
    : s.estado === "papelera"
      ? boton("Restaurar", () => s.restaurar(s).catch((e) => avisar(e.message, "mal")), { clase: "primario pequeno", icono: "deshacer" })
      : boton("Abrir en el Taller", () => s.ir("creador", { id: s.id }), { clase: "primario pequeno" }));
  s.accionPrincipal = accionPrincipal;

const opcionesSistema = (s) => s.estado !== "local" ? [
    s.estado === "web"
      ? { texto: "Traer para editar", icono: "descargar", accion: () => s.traer(s).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Restaurar de la papelera", icono: "deshacer", accion: () => s.restaurar(s).catch((e) => avisar(e.message, "mal")) },
    { texto: "Ver en el Taller", icono: "creador", accion: () => s.ir("creador", { id: s.id }) },
    "-",
    { texto: "Mover a…", icono: "carpeta", accion: () => s.moverDialogo([s.id]) },
    s.archivado
      ? { texto: "Volver al Taller", icono: "deshacer", accion: () => s.archivar([s.id], false).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Archivar (ocultar del Taller)", icono: "lista", accion: () => s.archivar([s.id], true).catch((e) => avisar(e.message, "mal")) },
  ] : [
    { texto: "Abrir en el Taller", icono: "creador", accion: () => s.ir("creador", { id: s.id }) },
    { texto: "Revisar archivos", icono: "lista", accion: () => s.ir("revision", { id: s.id }) },
    { texto: "Instalar en un proyecto…", icono: "proyectos", accion: async () => { await instalarEnProyecto(s.id, s.titulo); proyectos = await obtener("/api/proyectos").catch(() => s.proyectos); s.pintar(); } },
    { texto: "Descargar como zip", icono: "descargar", accion: () => descargarZipSistema(s.id).catch((e) => avisar(e.message, "mal")) },
    { texto: "Respaldo en GitHub…", icono: "subir", accion: () => dialogoGithubSistema(s.id, s.titulo).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Mover a…", icono: "carpeta", accion: () => s.moverDialogo([s.id]) },
    { texto: "Duplicar…", icono: "copiar", accion: () => s.duplicar(s).catch((e) => avisar(e.message, "mal")) },
    { texto: "Cambiar el nombre…", icono: "editar", accion: () => s.renombrar(s).catch((e) => avisar(e.message, "mal")) },
    s.archivado
      ? { texto: "Volver al Taller", icono: "deshacer", accion: () => s.archivar([s.id], false).catch((e) => avisar(e.message, "mal")) }
      : { texto: "Archivar (ocultar del Taller)", icono: "lista", accion: () => s.archivar([s.id], true).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Eliminar…", icono: "basura", peligro: true, accion: () => s.eliminar([s.id]).catch((e) => avisar(e.message, "mal")) },
  ];
  s.opcionesSistema = opcionesSistema;

const opcionesCarpeta = (c) => [
    { texto: "Nueva subcarpeta…", icono: "mas", accion: () => s.nuevaCarpeta(c.id) },
    { texto: "Cambiar el nombre…", icono: "editar", accion: () => s.renombrarCarpeta(c).catch((e) => avisar(e.message, "mal")) },
    { texto: "Mover a…", icono: "carpeta", accion: () => s.moverCarpetaDialogo(c).catch((e) => avisar(e.message, "mal")) },
    "-",
    { texto: "Borrar la carpeta…", icono: "basura", peligro: true, accion: () => s.borrarCarpeta(c).catch((e) => avisar(e.message, "mal")) },
  ];
  s.opcionesCarpeta = opcionesCarpeta;

const cuantos = (id) => s.datos.sistemas.filter((s) => (s.carpeta || null) === id).length;
  s.cuantos = cuantos;
}
