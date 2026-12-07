// Tabs of a project: assistant flow, review and more options.

import { get, post } from "../api.js";
import { t } from "../i18n/index.js";
import { h, clear, button, badge, confirm, notify, askFor } from "../ui.js";
import { quitarProyecto as removeProjectFlow } from "./remove-project.js";
import { editorFlujo as flowEditor } from "../flow.js";

export function pestanaFlujo({ ruta: path, estado: state, ir: go, recargar: reload }) {
  const systems = state.sistemas.map((p) => ({ id: p.id, titulo: p.titulo || p.id, descripcion: p.descripcion }));
  let changed = false;
  const saveBtn = button(t("flow_tab.save"), save, { class: "primario" });
  const editor = flowEditor(state.flujo, systems, () => { changed = true; });
  const presetsNode = h("div", { class: "pila" });

  async function save() {
    await post("/api/repo/flow", { repo: path, flujo: editor.valor() });
    changed = false;
    notify(t("flow_tab.saved"));
    await renderPresets();
  }

  async function asTemplate() {
    const data = await askFor({ title: t("flow_tab.as_template_title"), description: t("flow_tab.as_template_exp"),
      fields: [{ name: "nombre", label: t("flow_tab.name"), placeholder: t("flow_tab.name_help"), required: true }, { name: "descripcion", label: t("flow_tab.description") }] });
    if (!data) return;
    if (changed) await save();
    await post("/api/flows/from-project", { repo: path, ...data });
    notify(t("flow_tab.saved_library"));
  }

  async function asPreset() {
    const data = await askFor({ title: t("flow_tab.preset_title"), description: t("flow_tab.preset_exp"),
      fields: [{ name: "nombre", label: t("flow_tab.name"), placeholder: t("flow_tab.name_help2"), required: true }, { name: "descripcion", label: t("flow_tab.description") }] });
    if (!data) return;
    if (changed) await save();
    await post("/api/repo/flow/presets/save", { repo: path, ...data });
    notify(t("flow_tab.preset_saved"));
    await renderPresets();
  }

  async function renderPresets() {
    let list = [];
    try { list = await get("/api/repo/flow/presets", { repo: path }); } catch (_) { list = []; }
    if (!list.length) {
      return clear(presetsNode,
        h("p", { class: "tenue", text: t("flow_tab.presets_empty") }));
    }
    clear(presetsNode, h("ul", { class: "lista" }, list.map((p) => h("li", { class: "fila separada" },
      h("span", {}, h("b", { text: p.nombre || p.id }),
        h("div", { class: "tenue", text: `${p.id} \u00B7 ${p.flujo?.modo || "?"}` })),
      h("span", { class: "fila" },
        p.activo ? badge(t("flow_tab.active_badge"), "bien") : button(t("flow_tab.activate"), async () => {
          if (changed && !(await confirm({ title: t("flow_tab.unsaved_title"), text: t("flow_tab.unsaved_text") }))) return;
          await post("/api/repo/flow/presets/activate", { repo: path, id: p.id });
          notify(t("flow_tab.activated", { name: p.nombre || p.id }));
          reload();
        }, { class: "pequeno" }),
        button(t("flow_tab.delete"), async () => {
          if (!(await confirm({ title: t("flow_tab.delete_title"), text: t("flow_tab.delete_text", { name: p.nombre || p.id }) }))) return;
          await post("/api/repo/flow/presets/delete", { repo: path, id: p.id });
          notify(t("flow_tab.deleted"));
          await renderPresets();
          if (p.activo) reload();
        }, { class: "pequeno fantasma" }))))));
  }
  renderPresets().catch(() => {});

  return h("div", { class: "pila" },
    h("p", { class: "tenue", text: t("flow_tab.intro") }),
    h("div", { class: "tarjeta" }, editor.nodo),
    h("div", { class: "fila" }, saveBtn, button(t("flow_tab.save_preset_btn"), asPreset, { icono: "flujos" }),
      button(t("flow_tab.as_template"), asTemplate, { class: "fantasma" }),
      h("span", { class: "espacio" }), button(t("flow_tab.view_saved"), () => go("flujos"), { class: "fantasma" })),
    h("div", { class: "tarjeta pila" }, h("h3", { text: t("flow_tab.presets_title") }),
      h("p", { class: "tenue", text: t("flow_tab.presets_note") }), presetsNode),
    !state.sistemas.length ? h("p", { class: "tenue" }, t("flow_tab.tip"),
      " ", h("a", { href: "#", onclick: (e) => { e.preventDefault(); reload(); }, text: t("flow_tab.reload") })) : null);
}

export function pestanaSalud({ ruta: path, estado: state }) {
  const output = h("div", { class: "pila" });
  async function review() {
    const results = await post("/api/repo/verify", { repo: path });
    if (!results.length) return clear(output, h("p", { class: "tenue", text: t("health.no_checks") }));
    const failures = results.filter((r) => r.codigo);
    clear(output,
      h("div", { class: `banda ${failures.length ? "mal" : "bien"}` }, failures.length ? t("health.fail_count", { count: failures.length }) : t("health.all_ok")),
      h("ul", { class: "lista" }, results.map((r) => h("li", { style: "flex-direction:column;align-items:stretch" },
        h("div", { class: "fila separada" }, h("b", { text: (state.sistemas.find((p) => p.id === r.sistema) || {}).titulo || r.sistema }),
          r.codigo ? badge(t("health.problems_badge"), "mal") : badge(t("health.ok_badge"), "bien")),
        h("details", {}, h("summary", { text: t("health.details") }), h("div", { class: "tenue", text: r.verificacion }), h("pre", { text: r.salida || t("health.no_output") }))))));
  }
  const altered = state.sistemas.filter((p) => !p.integro);
  const automatic = h("div", { class: "pila" });
  const INTEGRATIONS = {
    workflow: ["health.workflow", ".github/workflows/uxyngraphar-verificar.yml"],
    precommit: ["health.precommit", ".git/hooks/pre-commit"],
  };
  async function renderAutomatic(current) {
    const e = current || await get("/api/repo/integration", { repo: path });
    clear(automatic, Object.entries(INTEGRATIONS).map(([tipo, [titleKey, file]]) => h("div", { class: "fila separada" },
      h("span", {}, h("b", { text: t(titleKey) }), h("div", { class: "tenue", text: file })),
      state.registrado ? button(e[tipo] ? t("agents.remove") : t("health.add"), async () => {
        renderAutomatic(await post("/api/repo/integration", { repo: path, tipo, accion: e[tipo] ? "quitar" : "agregar" }));
        notify(e[tipo] ? t("health.removed") : t("health.added"));
      }, { class: "pequeno" }) : badge(e[tipo] ? t("health.installed_badge") : t("health.not_badge"), e[tipo] ? "bien" : ""))));
  }
  renderAutomatic().catch(() => {});
  return h("div", { class: "pila" },
    h("p", { class: "tenue", text: t("health.intro") }),
    altered.length ? h("div", { class: "banda mal" }, t("health.modified_banner", { count: altered.length })) : null,
    h("div", {}, button(t("health.check_now"), review, { class: "primario", icono: "check" })), output,
    h("div", { class: "tarjeta pila" }, h("h3", { text: t("health.auto_title") }),
      h("p", { class: "tenue", text: t("health.auto_text") }),
      automatic));
}

export function pestanaOpciones({ ruta: path, estado: state, ir: go, recargar: reload }) {
  const unlinkFlow = async () => {
    const r = await removeProjectFlow({ ruta: path, nombre: state?.nombre });
    if (r) go("proyectos");
  };
  const uninstall = async () => {
    const r = await confirm({ title: t("options.uninstall_confirm_title"),
      text: t("options.uninstall_confirm_text"),
      yes: t("options.uninstall_yes"), danger: true, checkbox: t("options.uninstall_work_box") });
    if (!r) return;
    await post("/api/repo/uninstall", { repo: path, con_trabajo: r.casilla, confirmar: state.nombre });
    notify(t("options.uninstalled"));
    reload();
  };
  const undo = async () => {
    const list = await get("/api/repo/backups", { repo: path });
    if (!list.length) { notify(t("options.no_undo")); return; }
    const [last] = list;
    const r = await confirm({ title: t("options.undo_confirm_title"),
      text: t("options.undo_confirm_text", { reason: last.motivo, date: last.fecha.replace("T", " ") }),
      yes: t("options.undo_yes") });
    if (!r) return;
    await post("/api/repo/undo", { repo: path, respaldo: last.nombre, confirmar: state.nombre });
    notify(t("options.undone"));
    reload();
  };
  const uninstallBtn = button(t("options.uninstall_btn"), uninstall, { class: "peligro" });
  uninstallBtn.disabled = !state.sistemas.length;
  return h("div", { class: "pila" },
    h("div", { class: "tarjeta" }, h("h3", { text: t("options.folder_title") }), h("p", {}, h("code", { text: state.ruta })),
      button(t("options.copy_path"), async () => { await navigator.clipboard.writeText(state.ruta); notify(t("options.path_copied")); }, { class: "pequeno" })),
    state.registrado ? h("div", { class: "tarjeta" }, h("h3", { text: t("options.unlink_title") }),
      h("p", { class: "tenue", text: t("options.unlink_text") }), button(t("options.unlink_btn"), unlinkFlow)) : null,
    state.registrado ? h("div", { class: "tarjeta" }, h("h3", { text: t("options.undo_title") }),
      h("p", { class: "tenue", text: t("options.undo_text") }),
      button(t("options.undo_btn"), undo)) : null,
    h("div", { class: "tarjeta" }, h("h3", { text: t("options.uninstall_title") }),
      h("p", { class: "tenue", text: t("options.uninstall_card_text") }),
      uninstallBtn));
}
