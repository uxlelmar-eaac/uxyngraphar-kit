// Shared dialog to move systems to the trash.

import { post } from "../api.js";
import { h, notify, notifyWithAction, dialog } from "../ui.js";
import { t } from "../i18n/index.js";

/**
 * "Delete" (to the trash) dialog with project and web draft notices, and "Undo" in the notice.
 * `systems`: [{id, titulo}]. Returns what was deleted or null if cancelled.
 */
export async function deleteSystems(systems, { installedIn = () => [], web = [], onChange = async () => {} } = {}) {
  if (!systems.length) return null;
  const rows = systems.map((s) => {
    const where = installedIn(s.id);
    const b = (web || []).find((x) => x.slug === s.id);
    return h("li", {}, h("div", {}, h("b", { text: s.titulo }), " ", h("code", { text: s.id })),
      where.length ? h("div", { class: "aviso-linea", text: t("my_systems.delete.installed_line", { list: where.join(", ") }) }) : null,
      b ? h("div", { class: "aviso-linea", text: t("my_systems.delete.web_line", { suffix: b.version_publicada || b.publicado ? t("my_systems.delete.web_published") : "" }) }) : null);
  });
  const ok = await dialog({ title: systems.length === 1 ? t("my_systems.delete.title_one", { name: systems[0].titulo }) : t("my_systems.delete.title_many", { count: systems.length }),
    content: h("div", { class: "pila" }, h("ul", { class: "lista eliminar-lista" }, rows),
      h("p", { text: t("my_systems.delete.text") })),
    actions: [{ text: t("my_systems.delete.confirm"), class: "peligro lleno", action: () => true }] });
  if (!ok) return null;
  const deleted = await post("/api/my-systems/delete", { ids: systems.map((s) => s.id) });
  await onChange();
  notifyWithAction(deleted.length === 1 ? t("my_systems.delete.trash_one", { name: deleted[0].titulo }) : t("my_systems.delete.trash_many", { count: deleted.length }), t("my_systems.delete.undo"), async () => {
    for (const x of deleted) await post("/api/my-systems/restore", { entrada: x.entrada });
    await onChange();
    notify(deleted.length === 1 ? t("my_systems.delete.restored_one", { name: deleted[0].titulo }) : t("my_systems.delete.restored_many", { count: deleted.length }));
  });
  return deleted;
}

// Spanish alias (1.x compatibility): still imported by unmigrated views.
export { deleteSystems as eliminarSistemas };
