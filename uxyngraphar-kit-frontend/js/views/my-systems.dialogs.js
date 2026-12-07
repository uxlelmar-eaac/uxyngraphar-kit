// Folder and move dialogs in My systems.

import { post } from "../api.js";
import { h, notify, dialog, confirm } from "../ui.js";
import { t } from "../i18n/index.js";

export function createSystemsDialogs(ctx) {
  const {
    data, reload, change, move, moveFolder,
    childrenOf, descendantsOf,
  } = ctx;

  function folderOptions(selected, exclude = new Set()) {
    const options = [h("option", { value: "", text: t("my_systems.dialogs.root_option"), selected: !selected })];
    const walk = (parent, level) => {
      for (const c of childrenOf(parent)) {
        if (exclude.has(c.id)) continue;
        options.push(h("option", { value: c.id, selected: c.id === selected, text: `${"\u00a0\u00a0".repeat(level)}${c.nombre}` }));
        walk(c.id, level + 1);
      }
    };
    walk(null, 1);
    return options;
  }

  async function newFolder(parent = null) {
    const name = h("input", { type: "text", maxlength: "40", placeholder: t("my_systems.dialogs.name_placeholder"), "aria-label": t("projects.folder.name_aria") });
    const inside = h("select", { "aria-label": t("my_systems.dialogs.inside") }, folderOptions(parent));
    const id = await dialog({ title: t("projects.folder.new_title"), content: h("div", { class: "pila" },
      h("p", { class: "tenue", text: t("my_systems.dialogs.hint") }),
      h("label", { class: "campo" }, t("flow_tab.name"), name), h("label", { class: "campo" }, t("my_systems.dialogs.inside"), inside)),
      actions: [{ text: t("projects.folder.create_btn"), class: "primario", action: async () => {
        if (!name.value.trim()) { notify(t("projects.folder.need_name"), "mal"); return false; }
        const org = await post("/api/my-systems/folder", { accion: "crear", nombre: name.value, padre: inside.value || null });
        const fresh = org.carpetas.find((c) => (c.padre || null) === (inside.value || null) && c.nombre.toLowerCase() === name.value.trim().replace(/\s+/g, " ").toLowerCase());
        return fresh?.id || true;
      } }] });
    if (id) { await reload(); notify(t("my_systems.dialogs.created")); }
    return id;
  }

  async function renameFolder(c) {
    const name = h("input", { type: "text", maxlength: "40", value: c.nombre, "aria-label": t("projects.folder.name_aria") });
    const ok = await dialog({ title: t("my_systems.dialogs.rename_title", { name: c.nombre }), content: h("label", { class: "campo" }, t("flow_tab.name"), name),
      actions: [{ text: t("common.save"), class: "primario", action: async () => {
        if (!name.value.trim()) { notify(t("projects.folder.need_name"), "mal"); return false; }
        await post("/api/my-systems/folder", { accion: "renombrar", id: c.id, nombre: name.value });
        return true;
      } }] });
    if (ok) await reload();
  }

  async function moveFolderDialog(c) {
    const inside = h("select", { "aria-label": t("my_systems.dialogs.move_inside_aria") }, folderOptions(c.padre, new Set([c.id, ...descendantsOf(c.id)])));
    const target = await dialog({ title: t("my_systems.dialogs.move_folder_title", { name: c.nombre }), content: h("label", { class: "campo" }, t("my_systems.dialogs.inside"), inside),
      actions: [{ text: t("projects.folder.move_btn"), class: "primario", action: () => ({ padre: inside.value || null }) }] });
    if (target) await moveFolder(c.id, target.padre);
  }

  async function deleteFolder(c) {
    const subfolders = descendantsOf(c.id);
    const all = new Set([c.id, ...subfolders]);
    const inside = data.sistemas.filter((s) => all.has(s.carpeta));
    if (inside.length || subfolders.size) {
      const ok = await confirm({ title: t("projects.folder.delete_title", { name: c.nombre }), danger: true, yes: t("projects.folder.delete_btn"),
        text: t("my_systems.dialogs.delete_text", { count: inside.length, suffix: subfolders.size ? t("my_systems.dialogs.delete_sub", { count: subfolders.size }) : "" }) });
      if (!ok) return;
    }
    await change("/api/my-systems/folder", { accion: "borrar", id: c.id, confirmar: true }, t("my_systems.dialogs.deleted", { name: c.nombre }));
  }

  async function moveDialog(ids) {
    const one = ids.length === 1 ? data.sistemas.find((s) => s.id === ids[0]) : null;
    const inside = h("select", { "aria-label": t("my_systems.dialogs.move_to") }, folderOptions(one?.carpeta || null));
    const fresh = h("input", { type: "text", maxlength: "40", placeholder: t("my_systems.dialogs.new_folder_placeholder"), "aria-label": t("my_systems.dialogs.new_folder_aria") });
    const target = await dialog({ title: one ? t("my_systems.dialogs.move_one_title", { name: one.titulo }) : t("my_systems.dialogs.move_many_title", { count: ids.length }),
      content: h("div", { class: "pila" }, h("label", { class: "campo" }, t("my_systems.dialogs.folder_label"), inside),
        h("label", { class: "campo" }, t("my_systems.dialogs.new_inside"), fresh)),
      actions: [{ text: t("projects.folder.move_btn"), class: "primario", action: async () => {
        if (!fresh.value.trim()) return { carpeta: inside.value || null };
        const org = await post("/api/my-systems/folder", { accion: "crear", nombre: fresh.value, padre: inside.value || null });
        const name = fresh.value.trim().replace(/\s+/g, " ").toLowerCase();
        return { carpeta: org.carpetas.find((c) => (c.padre || null) === (inside.value || null) && c.nombre.toLowerCase() === name)?.id || null };
      } }] });
    if (target) await move(ids, target.carpeta);
  }

  return { newFolder, renameFolder, moveFolderDialog, deleteFolder, moveDialog, folderOptions };
}
