// Welcome after installing or updating: what the installer did, terminal command, shortcuts and first steps.

import { get, post } from "../api.js";
import { t } from "../i18n/index.js";
import { h, button, notify } from "../ui.js";
import { agregarProyectos } from "../explorer.js";   // explorer.js: migrated in a later batch
import { tarjetaAccesos } from "./tool.js";          // tool.js: migrated in a later batch (Spanish props below)

export async function vista(_params, { ir: go }) {
  const b = await get("/api/welcome");
  const title = b.anterior ? t("welcome.updated", { version: b.version }) : b.version ? t("welcome.ready_version", { version: b.version }) : t("welcome.ready");
  const path = b.path_pendiente && !b.en_path ? h("div", { class: "tarjeta pila" },
    h("h2", { text: t("welcome.path_title") }),
    h("p", { class: "tenue", text: t("welcome.path.text") }),
    h("div", {}, button(t("welcome.path.yes"), async () => notify(await post("/api/tool/path")), { class: "primario" }))) : null;

  return h("div", { class: "pila" },
    h("div", { class: "seccion" },
      h("h2", { text: title }),
      h("p", { class: "tenue", text: b.anterior
        ? t("welcome.before", { version: b.anterior })
        : t("welcome.quick") })),
    path,
    await tarjetaAccesos({ titulo: t("welcome.shortcuts_title"), explicacion: t("welcome.shortcuts_exp"), marcarPorDefecto: !b.accesos_preguntados }),
    h("div", { class: "tarjeta pila" }, h("h2", { text: t("welcome.first_steps") }),
      h("p", { class: "tenue", text: t("welcome.steps.text") }),
      h("div", { class: "fila" },
        button(t("welcome.add_projects"), async () => { if ((await agregarProyectos()).length) go("proyectos"); }, { class: "primario", icono: "mas" }),
        button(t("welcome.go_home"), () => go("inicio")))),
    (b.pasos || []).length ? h("details", {}, h("summary", { text: t("welcome.installer_log") }), h("pre", { text: b.pasos.join("\n") })) : null);
}
