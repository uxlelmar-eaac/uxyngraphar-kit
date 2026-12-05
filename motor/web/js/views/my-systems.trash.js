// Trash view of systems.

import { get, post } from "../api.js";
import { h, clear, empty, button, confirm, notify } from "../ui.js";
import { t } from "../i18n/index.js";

// `pintarPapelera`: legacy Spanish name still imported by an unmigrated view.
export async function renderTrash(body, reload) {
  clear(body, h("p", { class: "tenue", text: t("my_systems.trash.loading") }));
  const entries = await get("/api/my-systems/trash");
  if (!entries.length) {
    clear(body, empty(t("my_systems.trash.empty_title"), t("my_systems.trash.empty_text")));
    return;
  }
  const restore = async (e) => {
    const r = await post("/api/my-systems/restore", { entrada: e.entrada });
    await reload();
    notify(t("my_systems.trash.restored", { name: r.titulo, folder: r.carpeta ? t("my_systems.trash.in_folder", { name: r.carpeta }) : "" }));
  };
  const removeForever = async (e) => {
    const ok = await confirm({ title: t("my_systems.trash.delete_forever_title", { name: e.titulo }), danger: true, yes: t("my_systems.trash.delete_forever_yes"),
      text: t("my_systems.trash.delete_forever_text", { id: e.id, version: e.version }) });
    if (!ok) return;
    await post("/api/my-systems/empty-trash", { entrada: e.entrada, confirmar: true });
    await reload();
    notify(t("my_systems.trash.deleted_forever"));
  };
  const emptyAll = async () => {
    const ok = await confirm({ title: t("my_systems.trash.empty_all_title"), danger: true, yes: t("my_systems.trash.empty_all_yes"),
      text: t("my_systems.trash.empty_all_text", { count: entries.length }) });
    if (!ok) return;
    await post("/api/my-systems/empty-trash", { confirmar: true });
    await reload();
    notify(t("my_systems.trash.emptied"));
  };
  clear(body, h("div", { class: "fila separada" }, h("p", { class: "tenue", text: t("my_systems.trash.intro") }),
    button(t("my_systems.trash.empty_all_yes"), emptyAll, { class: "peligro pequeno", icono: "basura" })),
  h("ul", { class: "lista papelera" }, entries.map((e) => h("li", { class: "fila separada", "data-entrada": e.entrada },
    h("div", {}, h("b", { text: e.titulo }), " ", h("code", { class: "tenue", text: `${e.id} ${e.version}` }),
      h("div", { class: "tenue", text: t("my_systems.trash.deleted_at", { date: String(e.eliminado || "").slice(0, 16).replace("T", " ") }) + (e.nombre_carpeta ? t("my_systems.trash.was_in", { name: e.nombre_carpeta }) : "") }),
      e.choca ? h("div", { class: "aviso-linea", text: t("my_systems.trash.conflict") }) : null),
    h("div", { class: "fila" }, button(t("my_systems.trash.restore"), () => restore(e), { class: "primario pequeno", icono: "deshacer" }),
      button(t("my_systems.trash.delete_forever_yes"), () => removeForever(e), { class: "fantasma pequeno peligro" }))))));
}

// Spanish alias (1.x compatibility): still imported by an unmigrated view.
export { renderTrash as pintarPapelera };
