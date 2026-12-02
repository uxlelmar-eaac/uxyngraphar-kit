/** editor-archivos.util */
import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, confirmar, pedirDatos, icono, menu } from "../ui.js";
import { crearEditor, lenguajeDe, NOMBRE_LENGUAJE, markdownANodos, vistaDiferenciasCodigo, divisor } from "../editor-codigo.js";
import { diferenciasLineas } from "./creador.js";

import * as _pre from "./editor-archivos.pasos.js";
import { PREFERIDOS, RE_ARCHIVO_LINEA, arbolDeRutas, tamanoLegible, vistaBinaria, erroresPorArchivo } from "./editor-archivos.pasos.js";

export function instalar_util(s) {
  const _p = _pre;

async function recargar() {
    s.guardarEstadoActiva();
    await s.cargarLista();
    for (const p of [...s.pestanas]) {
      if (p.tipo !== "archivo") continue;
      if (!s.rutas.includes(p.rel)) { if (!s.sucia(p)) s.quitarPestana(p); else p.nota = "Este archivo ya no está en el disco: al guardar se vuelve a crear."; continue; }
      let actual = null;
      try { actual = (await obtener("/api/catalogo/archivo", { id: s.id, rel: p.rel })).contenido; } catch { /* */ }
      if (actual === null || actual === p.enDisco) continue;
      if (s.sucia(p)) p.nota = `${p.rel} cambió mientras lo editabas. Tus cambios siguen aquí; al guardar sustituyes la versión nueva.`;
      else p.texto = actual;
      p.enDisco = actual;
    }
    s.mostrarActiva();
    s.pintarPestanas();
    await s.refrescarErrores();
  }
  s.recargar = recargar;

function saltarAMarcador() {
    if (s.activa?.tipo !== "archivo") return avisar("Abre un archivo primero.");
    const area = s.editor.area;
    const patron = /\{\{[^{}]*\}\}/g;
    patron.lastIndex = area.selectionEnd || 0;
    let m = patron.exec(area.value);
    if (!m) { patron.lastIndex = 0; m = patron.exec(area.value); }
    if (!m) return avisar("Este archivo no tiene huecos {{…}} por rellenar.");
    area.focus();
    area.setSelectionRange(m.index, m.index + m[0].length);
  }
  s.saltarAMarcador = saltarAMarcador;
}
