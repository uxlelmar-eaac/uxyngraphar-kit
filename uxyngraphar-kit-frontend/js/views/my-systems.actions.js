// Per-system actions and option menus.

import { get, post } from "../api.js";
import { h, button, notify, notifyWithAction, dialog } from "../ui.js";
import { descargarZipSistema as downloadZip, instalarEnProyecto as installIntoProject } from "./creator-editor.js"; // creator-editor.js: later batch
import { dialogoGithubSistema as systemGithubDialog } from "./github.js";
import { slugOf } from "./my-systems.prefs.js";
import { eliminarSistemas as deleteSystems } from "./my-systems.delete.js";
import { t } from "../i18n/index.js";

export function createSystemsActions(ctx) {
  const {
    data, projects, setProjects, reload, render, picked,
    installedIn, fetchDrafts, go,
    moveDialog,
  } = ctx;

  function idFromTitleFields(initialTitle, initialId) {
    const title = h("input", { type: "text", value: initialTitle, placeholder: t("my_systems.actions.title_placeholder"), "aria-label": t("my_systems.actions.title_aria") });
    const id = h("input", { type: "text", value: initialId, spellcheck: false, "aria-label": t("my_systems.actions.id_aria"), class: "mono" });
    let touched = false;
    id.addEventListener("input", () => { touched = true; });
    title.addEventListener("input", () => { if (!touched) id.value = slugOf(title.value); });
    return { title, id };
  }

  const openInEditor = (id) => go("editor", { sistema: id });

  async function pullFromWeb(s) {
    const r = await post("/api/creator/pull", { slug: s.id });
    if (r?.conflicto) { openInEditor(s.id); return; }
    await reload();
    notifyWithAction(t("my_systems.actions.pulled", { name: s.titulo }), t("my_systems.actions.open_editor"), () => openInEditor(s.id));
  }
  async function restore(s) {
    await post("/api/my-systems/restore", { entrada: s.entrada });
    await reload();
    notify(t("my_systems.actions.restored", { name: s.titulo }));
  }

  async function duplicate(s) {
    const c = idFromTitleFields("", "");
    const r = await dialog({ title: t("my_systems.actions.dup_title", { name: s.titulo }), content: h("div", { class: "pila" },
      h("p", { class: "tenue", text: t("my_systems.actions.dup_text") }),
      h("label", { class: "campo" }, t("my_systems.actions.dup_title_label"), c.title),
      h("label", { class: "campo" }, t("my_systems.actions.dup_id_label"), c.id),
      h("p", { class: "tenue", text: t("my_systems.actions.dup_hint") })),
      actions: [{ text: t("my_systems.actions.duplicate"), class: "primario", action: () => post("/api/my-systems/duplicate", { id: s.id, nuevo_id: c.id.value.trim(), titulo: c.title.value.trim() }) }] });
    if (!r) return;
    await reload();
    notify(t("my_systems.actions.dup_done", { id: r.id }) + (r.frases_quitadas?.length ? t("my_systems.actions.dup_phrases", { list: r.frases_quitadas.join("\u00BB, \u00AB") }) : ""));
  }

  async function rename(s) {
    const c = idFromTitleFields(s.titulo, s.id);
    const where = installedIn(s.id);
    const r = await dialog({ title: t("my_systems.actions.rename_title", { name: s.titulo }), content: h("div", { class: "pila" },
      h("label", { class: "campo" }, t("my_systems.actions.title_label"), c.title),
      h("label", { class: "campo" }, t("my_systems.actions.id_label"), c.id),
      h("p", { class: "tenue", text: t("my_systems.actions.rename_hint") }),
      h("div", { class: "banda aviso", text: t("my_systems.actions.rename_warning")
        + (where.length ? t("my_systems.actions.rename_projects", { list: where.join(", ") }) : "")
        + t("my_systems.actions.rename_web") })),
      actions: [{ text: t("common.save"), class: "primario", action: () => post("/api/my-systems/rename", { id: s.id, titulo: c.title.value.trim(), nuevo_id: c.id.value.trim() }) }] });
    if (!r) return;
    await reload();
    if (r.anterior) {
      notifyWithAction(t("my_systems.actions.renamed_now", { id: r.id }), t("my_systems.delete.undo"), async () => {
        await post("/api/my-systems/delete", { ids: [r.id] });
        await post("/api/my-systems/restore", { entrada: r.anterior.entrada });
        await reload();
        notify(t("my_systems.actions.back_to", { id: r.anterior.id }));
      });
    } else notify(t("my_systems.actions.title_changed"));
  }

  async function archive(ids, yes) {
    await post("/api/my-systems/archive", { ids, archivar: yes });
    await reload();
    notifyWithAction(yes ? t("my_systems.actions.archived_done", { name: ids.length === 1 ? `\u00AB${ids[0]}\u00BB` : String(ids.length) }) : t("my_systems.actions.unarchived"),
      t("my_systems.delete.undo"), async () => { await post("/api/my-systems/archive", { ids, archivar: !yes }); await reload(); });
  }
  async function remove(ids) {
    const systems = ids.map((id) => data.sistemas.find((s) => s.id === id)).filter((s) => s && s.estado === "local");
    if (!systems.length) { notify(t("my_systems.actions.only_local"), "mal"); return; }
    const deleted = await deleteSystems(systems, { installedIn, web: await fetchDrafts(), onChange: reload });
    if (deleted) for (const id of ids) picked.delete(id);
  }

  const mainAction = (s) => (s.estado === "web"
    ? button(t("my_systems.actions.bring"), () => pullFromWeb(s).catch((e) => notify(e.message, "mal")), { class: "primario pequeno", icono: "descargar" })
    : s.estado === "papelera"
      ? button(t("my_systems.trash.restore"), () => restore(s).catch((e) => notify(e.message, "mal")), { class: "primario pequeno", icono: "deshacer" })
      : button(t("my_systems.actions.open_editor"), () => openInEditor(s.id), { class: "primario pequeno", icono: "editar" }));

  const systemMenu = (s) => s.estado !== "local" ? [
    s.estado === "web"
      ? { text: t("my_systems.actions.bring"), icono: "descargar", action: () => pullFromWeb(s).catch((e) => notify(e.message, "mal")) }
      : { text: t("my_systems.actions.restore_menu"), icono: "deshacer", action: () => restore(s).catch((e) => notify(e.message, "mal")) },
    "-",
    { text: t("my_systems.card.move_to"), icono: "carpeta", action: () => moveDialog([s.id]) },
    s.archivado
      ? { text: t("my_systems.actions.back_to_systems"), icono: "deshacer", action: () => archive([s.id], false).catch((e) => notify(e.message, "mal")) }
      : { text: t("my_systems.actions.archive_hide"), icono: "lista", action: () => archive([s.id], true).catch((e) => notify(e.message, "mal")) },
  ] : [
    { text: t("my_systems.actions.open_editor"), icono: "editar", action: () => openInEditor(s.id) },
    { text: t("my_systems.actions.review_menu"), icono: "lista", action: () => go("editor", { sistema: s.id, vista: "revisar" }) },
    { text: t("my_systems.actions.install_project"), icono: "proyectos", action: async () => { await installIntoProject(s.id, s.titulo); setProjects(await get("/api/projects").catch(() => projects)); render(); } },
    { text: t("my_systems.actions.download_zip"), icono: "descargar", action: () => downloadZip(s.id).catch((e) => notify(e.message, "mal")) },
    { text: t("my_systems.actions.github_backup"), icono: "subir", action: () => systemGithubDialog(s.id, s.titulo).catch((e) => notify(e.message, "mal")) },
    "-",
    { text: t("my_systems.card.move_to"), icono: "carpeta", action: () => moveDialog([s.id]) },
    { text: t("my_systems.actions.duplicate_menu"), icono: "copiar", action: () => duplicate(s).catch((e) => notify(e.message, "mal")) },
    { text: t("my_systems.actions.rename_menu"), icono: "editar", action: () => rename(s).catch((e) => notify(e.message, "mal")) },
    s.archivado
      ? { text: t("my_systems.actions.back_to_systems"), icono: "deshacer", action: () => archive([s.id], false).catch((e) => notify(e.message, "mal")) }
      : { text: t("my_systems.actions.archive_hide"), icono: "lista", action: () => archive([s.id], true).catch((e) => notify(e.message, "mal")) },
    "-",
    { text: t("my_systems.actions.remove_menu"), icono: "basura", danger: true, action: () => remove([s.id]).catch((e) => notify(e.message, "mal")) },
  ];

  return { accionPrincipal: mainAction, opcionesSistema: systemMenu, eliminar: remove, archivar: archive, traer: pullFromWeb, editarEnEditor: openInEditor };
}

export function folderMenu(ctx, c) {
  const { newFolder, renameFolder, moveFolderDialog, deleteFolder } = ctx;
  return [
    { text: t("my_systems.actions.new_subfolder"), icono: "mas", action: () => newFolder(c.id) },
    { text: t("my_systems.actions.rename_menu"), icono: "editar", action: () => renameFolder(c).catch((e) => notify(e.message, "mal")) },
    { text: t("my_systems.card.move_to"), icono: "carpeta", action: () => moveFolderDialog(c).catch((e) => notify(e.message, "mal")) },
    "-",
    { text: t("my_systems.actions.delete_folder_menu"), icono: "basura", danger: true, action: () => deleteFolder(c).catch((e) => notify(e.message, "mal")) },
  ];
}
