// "Memories" tab of a project: what the assistant and the person agree to remember, per system.
// The assistant only proposes; here the person approves, archives or creates active memories.

import { get, post } from "../api.js";
import { t } from "../i18n/index.js";
import { h, button, badge, notify, askFor, empty } from "../ui.js";

const STATUS_LABELS = { propuesta: ["memories.status.propuesta", "aviso"], vigente: ["memories.status.vigente", "bien"], archivada: ["memories.status.archivada", ""] };

function slug(text) {
  return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "memoria";
}

// `pestanaMemorias`: legacy Spanish name still imported by project.js until its batch.
export async function memoriesTab({ ruta: path, estado: state, recargar: reload }) {
  const systems = await get("/api/repo/memories", { repo: path });
  if (!systems.length) return empty(t("memories.empty_title"), t("memories.empty_text"));
  const pending = systems.reduce((n, s) => n + s.propuestas, 0);

  const act = (apiPath, s, m, message) => async () => {
    await post(apiPath, { repo: path, sistema: s.id, id: m.id });
    notify(message);
    reload();
  };
  const create = (s) => async () => {
    const data = await askFor({ title: t("memories.new_title", { system: s.titulo }),
      description: t("memories.new_exp"),
      fields: [{ name: "titulo", label: t("memories.field.title"), required: true },
        { name: "texto", label: t("memories.field.text") }, { name: "motivo", label: t("memories.field.reason") },
        { name: "valida_hasta", label: t("memories.field.valid") }], yes: t("memories.save") });
    if (!data) return;
    await post("/api/repo/memories/new", { repo: path, sistema: s.id, slug: slug(data.titulo), ...data });
    notify(t("memories.saved"));
    reload();
  };

  const row = (s, m) => {
    const [textKey, tone] = STATUS_LABELS[m.status] || ["memories.status.no_status", "mal"];
    return h("li", { style: "flex-direction:column;align-items:stretch" },
      h("div", { class: "fila separada" }, h("span", {}, h("b", { text: m.titulo }),
        h("div", { class: "tenue", text: `${m.id} \u00B7 ${m.autor === "agente" ? t("memories.by_agent") : t("memories.by_person")}${m.fecha ? ` \u00B7 ${m.fecha}` : ""}` })),
      h("span", { class: "fila" }, m.caducada ? badge(t("memories.expired"), "mal") : null, badge(t(textKey), tone))),
      h("details", {}, h("summary", { text: t("memories.view") }), h("pre", { text: m.contenido })),
      state.registrado && m.status !== "archivada" ? h("div", { class: "acciones" },
        m.status === "propuesta" ? button(t("memories.approve"), act("/api/repo/memories/approve", s, m, t("memories.approved")), { class: "primario pequeno" }) : null,
        button(t("memories.archive"), act("/api/repo/memories/archive", s, m, t("memories.archived")), { class: "pequeno" })) : null);
  };

  return h("div", { class: "pila" },
    h("p", { class: "tenue", text: t("memories.intro") }),
    pending ? h("div", { class: "banda aviso" }, t("memories.pending_banner", { count: pending })) : null,
    systems.map((s) => h("div", { class: "tarjeta pila" },
      h("div", { class: "fila separada" }, h("h3", { text: s.titulo }),
        state.registrado ? button(t("memories.new_button"), create(s), { class: "pequeno" }) : null),
      s.memorias.length ? h("ul", { class: "lista" }, s.memorias.map((m) => row(s, m)))
        : h("p", { class: "tenue", text: t("memories.none_yet") }))));
}

// Spanish alias (1.x compatibility): still imported by project.js.
export { memoriesTab as pestanaMemorias };
