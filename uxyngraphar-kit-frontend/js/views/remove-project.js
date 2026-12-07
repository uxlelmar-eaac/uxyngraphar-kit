// Remove a project from the panel (1.5.21): "Unlink only" (leaves the list and its groups; the folder
// is not touched) or "Remove everything" (also removes what uxyngraphar put there). Before confirming,
// the exact list of files and systems is shown; what the person modified is backed up and what
// uxyngraphar did not create is not touched.

import { get, post } from "../api.js";
import { t } from "../i18n/index.js";
import { h, notify, dialog, badge } from "../ui.js";

const group = (title, rows, cls = "") => (rows.length
  ? h("div", { class: `quitar-grupo ${cls}`.trim() }, h("h4", { text: t("remove.group_count", { name: title, count: rows.length }) }),
    h("ul", { class: "quitar-lista" }, rows.map((f) => (typeof f === "string" ? h("li", { text: f }) : f))))
  : null);

function planList(p) {
  return h("div", { class: "pila" },
    group(t("remove.groups.systems"), p.sistemas.map((s) => h("li", {}, `${s.id} ${s.version || ""} `,
      s.modificados.length ? badge(t("remove.modified_by_you", { count: s.modificados.length }), "nota") : null))),
    group(t("remove.groups.delete"), p.borrar),
    group(t("remove.groups.edit"), p.editar),
    group(t("remove.groups.backup"), p.respaldar, "aviso"),
    group(t("remove.groups.keep"), [...p.ajenos.map((a) => `${a} (${t("remove.not_created")})`), ...p.conservar]));
}

function groupsText(p) {
  if (!p.grupos.length) return null;
  const staying = p.grupos.filter((g) => !p.grupos_que_desaparecen.includes(g));
  return h("p", { class: "tenue", text: [
    staying.length ? (staying.length === 1 ? t("remove.leaves_group", { groups: staying.map((g) => `\u00AB${g}\u00BB`).join(", ") }) : t("remove.leaves_groups", { groups: staying.map((g) => `\u00AB${g}\u00BB`).join(", ") })) : "",
    p.grupos_que_desaparecen.length ? (p.grupos_que_desaparecen.length === 1 ? t("remove.groups_deleted_one", { groups: p.grupos_que_desaparecen.map((g) => `\u00AB${g}\u00BB`).join(", ") }) : t("remove.groups_deleted_many", { groups: p.grupos_que_desaparecen.map((g) => `\u00AB${g}\u00BB`).join(", ") })) : "",
  ].filter(Boolean).join(" ") });
}

function summary(r) {
  const lines = [...r.hechos];
  if (r.respaldo) lines.push(t("remove.backup_line", { path: r.respaldo }));
  for (const c of r.conservados || []) lines.push(t("remove.kept_line", { item: c }));
  for (const g of r.grupos_borrados || []) lines.push(t("remove.group_deleted_line", { name: g }));
  for (const g of r.grupos_actualizados || []) lines.push(t("remove.group_left_line", { name: g }));
  for (const x of r.restos || []) lines.push(t("remove.review_line", { item: x }));
  return lines;
}

/** Opens the dialog and does what was picked. Returns the server result or null if cancelled. */
export async function removeProject({ ruta: path, nombre: name }) {
  const p = await get("/api/projects/remove-plan", { ruta: path });
  const unlink = h("input", { type: "radio", name: "remove-mode", value: "unlink", checked: true });
  const all = h("input", { type: "radio", name: "remove-mode", value: "all", disabled: !p.existe });
  const detail = h("div", { class: "pila", hidden: true }, planList(p));
  all.addEventListener("change", () => { detail.hidden = !all.checked; });
  unlink.addEventListener("change", () => { detail.hidden = !all.checked; });
  const nothing = !p.sistemas.length && !p.borrar.length && !p.editar.length;
  const picked = await dialog({
    title: t("remove.title", { name: name || p.nombre }),
    content: h("div", { class: "pila" },
      !p.existe ? h("div", { class: "banda aviso", text: t("remove.missing_folder") }) : null,
      h("div", { class: "quitar-opciones", role: "radiogroup", "aria-label": t("remove.aria") },
        h("label", { class: "quitar-opcion" }, unlink, h("span", {}, h("b", { text: t("remove.unlink_only") }),
          h("div", { class: "tenue", text: t("remove.unlink_only_text") }))),
        h("label", { class: "quitar-opcion peligro" }, all, h("span", {}, h("b", { text: t("remove.remove_all") }),
          h("div", { class: "tenue", text: nothing && p.existe
            ? t("remove.nothing_text")
            : t("remove.all_text") })))),
      groupsText(p),
      detail),
    actions: [{ text: t("remove.continue"), class: "primario", action: () => (all.checked ? "all" : "unlink") }],
  });
  if (!picked) return null;
  if (picked === "all") {
    const understood = h("input", { type: "checkbox" });
    const ok = await dialog({
      title: t("remove.confirm_title", { name: p.nombre }),
      content: h("div", { class: "pila" },
        h("p", { text: t("remove.confirm_base", { systems: p.sistemas.length, items: p.borrar.length, edits: p.editar.length })
          + (p.respaldar.length ? t("remove.confirm_backup", { count: p.respaldar.length }) : "")
          + t("remove.confirm_tail") }),
        h("label", { class: "casilla" }, understood, h("span", { text: t("remove.confirm_box") }))),
      actions: [{ text: t("remove.remove_all"), class: "peligro lleno", action: () => {
        if (!understood.checked) { notify(t("remove.need_box"), "mal"); return false; }
        return true;
      } }],
    });
    if (!ok) return null;
  }
  const r = await post("/api/projects/remove", { ruta: p.ruta, ...(picked === "all" ? { todo: true, confirmar: true } : {}) });
  const lines = summary(r);
  if (picked === "all" || (r.grupos_borrados || []).length) {
    await dialog({ title: picked === "all" ? t("remove.done_all_title", { name: p.nombre }) : t("remove.done_unlink_title", { name: p.nombre }),
      content: h("ul", { class: "lista" }, lines.map((l) => h("li", { text: l }))), actions: [{ text: t("remove.ok"), class: "primario" }], cancel: null });
  } else {
    notify(t("remove.unlinked", { name: p.nombre }) + ((r.grupos_actualizados || []).length ? t("remove.and_groups", { count: r.grupos_actualizados.length }) : ""));
  }
  return r;
}

// Spanish alias (1.x compatibility): still imported by unmigrated views.
export { removeProject as quitarProyecto };
