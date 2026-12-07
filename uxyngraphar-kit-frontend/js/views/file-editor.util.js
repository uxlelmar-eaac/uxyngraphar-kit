/** file-editor.util - installs the reload and gap-navigation methods on the shared editor state.
 * The `s.*` members are the file-editor family state contract (set in file-editor.js); they keep their
 * names until the whole family migrates together. */
import { obtener } from "../api.js";
import { notify } from "../ui.js";
import { t } from "../i18n/index.js";

export function instalar_util(s) {

async function recargar() {
    s.guardarEstadoActiva();
    await s.cargarLista();
    for (const p of [...s.pestanas]) {
      if (p.tipo !== "archivo") continue;
      if (!s.rutas.includes(p.rel)) { if (!s.sucia(p)) s.quitarPestana(p); else p.nota = t("fe_util.gone"); continue; }
      let actual = null;
      try { actual = (await obtener("/api/catalog/file", { id: s.id, rel: p.rel })).contenido; } catch { /* */ }
      if (actual === null || actual === p.enDisco) continue;
      if (s.sucia(p)) p.nota = `${p.rel}${t("fe_util.changed_under")}`;
      else p.texto = actual;
      p.enDisco = actual;
    }
    s.mostrarActiva();
    s.pintarPestanas();
    await s.refrescarErrores();
  }
  s.recargar = recargar;

function saltarAMarcador() {
    if (s.activa?.tipo !== "archivo") return notify(t("fe_util.open_first"));
    const area = s.editor.area;
    const pattern = /\{\{[^{}]*\}\}/g;
    pattern.lastIndex = area.selectionEnd || 0;
    let m = pattern.exec(area.value);
    if (!m) { pattern.lastIndex = 0; m = pattern.exec(area.value); }
    if (!m) return notify(t("fe_util.no_gaps"));
    area.focus();
    area.setSelectionRange(m.index, m.index + m[0].length);
  }
  s.saltarAMarcador = saltarAMarcador;
}
