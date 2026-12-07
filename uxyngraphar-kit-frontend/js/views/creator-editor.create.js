// Basic form of sistema.uxyn.json and the "create system" dialog (skeleton, import, agent or spec).

import { obtener, enviar } from "../api.js";
import { h, clear, button, notify, dialog, icon } from "../ui.js";
import { inicioConAgente } from "./creator-home.js";
import { modoImportar } from "./import-system.js";
import { t } from "../i18n/index.js";
import { FAMILIAS, PIEZAS } from "./creator-editor.js";

const leerJSON = (texto) => { try { return JSON.parse(texto); } catch { return null; } };


export async function formularioBasico(id, alGuardar) {
  const original = (await obtener("/api/catalog/file", { id, rel: "sistema.uxyn.json" })).contenido;
  const datos = leerJSON(original);
  if (!datos) return h("div", { class: "banda aviso", text: t("cce.invalid_json") });
  const titulo = h("input", { type: "text", value: datos.titulo || "", "aria-label": t("my_systems.actions.title_aria") });
  const descripcion = h("textarea", { rows: 2, class: "breve", "aria-label": t("cce.solves_aria"), text: datos.descripcion || "" });
  const familia = h("select", { "aria-label": t("cce.type_aria") }, Object.entries(FAMILIAS).map(([v, key]) => h("option", { value: v, text: t(key), selected: v === datos.familia })));
  const lineas = (lista, campo) => (lista || []).map((x) => x[campo] || "").join("\n");
  const problemas = h("textarea", { rows: 3, class: "breve", "aria-label": t("cce.problems_aria"), text: lineas(datos.alcance?.problemas, "descripcion") });
  const fuera = h("textarea", { rows: 2, class: "breve", "aria-label": t("cce.out_aria"), text: lineas(datos.alcance?.fuera_de_alcance, "tema") });
  const activacion = h("input", { type: "text", value: (datos.activacion || []).join(", "), "aria-label": t("cce.activation_aria") });
  const sinTildes = (x) => x.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  // Problem ids: at most 40 characters, cutting between words (never "...-revision-a").
  const slug = (x, i) => {
    let s = sinTildes(x).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    if (s.length > 40) {
      const cut = s.slice(0, 41);
      s = cut.includes("-") ? cut.replace(/-[^-]*$/, "") : s.slice(0, 40);
    }
    return s || `problema-${i + 1}`;
  };
  // Activation phrases: lowercase ASCII, no accents or signs (as the naming policy requires).
  const frase = (x) => sinTildes(x).replace(/[^a-z0-9 -]+/g, " ").replace(/\s+/g, " ")
    .replace(/ ?-[ -]*/g, "-").replace(/^[ -]+|[ -]+$/g, "");
  const separar = (x) => x.value.split("\n").map((linea) => linea.trim()).filter(Boolean);

  async function guardar() {
    const actual = leerJSON((await obtener("/api/catalog/file", { id, rel: "sistema.uxyn.json" })).contenido) || datos;
    actual.titulo = titulo.value.trim();
    actual.descripcion = descripcion.value.trim();
    actual.familia = familia.value;
    actual.activacion = [...new Set(activacion.value.split(",").map(frase).filter(Boolean))];
    actual.alcance = actual.alcance || {};
    const previos = actual.alcance.problemas || [];
    actual.alcance.problemas = separar(problemas).map((d, i) => ({ ...(previos[i] || {}), id: previos[i]?.id || slug(d, i), descripcion: d }));
    const previosFuera = actual.alcance.fuera_de_alcance || [];
    actual.alcance.fuera_de_alcance = separar(fuera).map((x, i) => ({ derivar_a: null, ...(previosFuera[i] || {}), tema: x }));
    const r = await enviar("/api/catalog/file", { id, rel: "sistema.uxyn.json", contenido: JSON.stringify(actual, null, 2) + "\n" });
    notify(r.errores.length ? t("cce.saved_partial") : t("fe_edit.saved", { rel: "sistema.uxyn.json" }), r.errores.length ? "mal" : "");
    await alGuardar();
  }

  return h("div", { class: "pila" },
    h("label", { class: "campo" }, t("my_systems.actions.title_label"), titulo),
    h("label", { class: "campo" }, t("cce.solves_label"), descripcion),
    h("label", { class: "campo" }, t("cce.type_label"), familia),
    h("label", { class: "campo" }, t("cce.problems_label"), problemas),
    h("label", { class: "campo" }, t("cce.out_label"), fuera),
    h("label", { class: "campo" }, t("cce.activation_label"), activacion),
    h("div", { class: "fila" }, button(t("common.save"), guardar, { class: "primario pequeno", icono: "check" })));
}

export async function crearSistema(modoInicial = "esqueleto") {
  const id = h("input", { type: "text", placeholder: t("cce.id_placeholder"), "aria-label": t("import.id_label") });
  const titulo = h("input", { type: "text", "aria-label": t("my_systems.actions.title_aria") });
  const descripcion = h("input", { type: "text", "aria-label": t("cce.solves_aria") });
  const familia = h("select", { "aria-label": t("cce.type_aria") }, Object.entries(FAMILIAS).map(([v, key]) => h("option", { value: v, text: t(key) })));
  const casillas = Object.keys(PIEZAS).map((p) => h("input", { type: "checkbox", value: p, checked: !["andamiaje", "componentes"].includes(p) }));
  const esqueleto = h("div", { class: "pila" },
    h("label", { class: "campo" }, t("my_systems.actions.title_label"), titulo),
    h("label", { class: "campo" }, t("cce.id_label"), id),
    h("label", { class: "campo" }, t("cce.solves_label"), descripcion), h("label", { class: "campo" }, t("cce.type_label"), familia),
    h("div", {}, h("b", { text: t("ce.tab.pieces") }), h("div", { class: "fila" }, Object.keys(PIEZAS).map((p, i) => h("label", { class: "casilla" }, casillas[i], t(PIEZAS[p]))))),
    h("p", { class: "tenue", text: t("cce.skeleton_hint") }));
  titulo.addEventListener("input", () => {
    if (id.dataset.tocado) return;
    id.value = titulo.value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  });
  id.addEventListener("input", () => { id.dataset.tocado = "1"; });
  const spec = h("textarea", { "aria-label": t("cce.spec_aria"), spellcheck: "false", rows: 18 });
  const resultado = h("div", { class: "tenue" });
  spec.value = JSON.stringify(await obtener("/api/catalog/template-spec", {}), null, 2);
  const leerSpec = () => {
    try { return JSON.parse(spec.value); } catch (e) { throw new Error(t("cce.spec_invalid", { error: e.message })); }
  };
  const mostrar = (r) => clear(resultado,
    r.errores.length ? h("ul", {}, r.errores.map((e) => h("li", { text: `${t("cce.error_prefix")}${e}` }))) : h("div", { text: t("cce.no_errors", { count: r.archivos.length }) }),
    r.avisos.length ? h("ul", {}, r.avisos.map((a) => h("li", { text: `${t("cce.warning_prefix")}${a}` }))) : null);
  const desdeSpec = h("div", { class: "pila", hidden: true },
    h("p", { class: "tenue", text: t("cce.spec_hint") }),
    spec, h("div", { class: "fila" }, button(t("github.test_connection"), async () => mostrar(await enviar("/api/catalog/generate", { spec: leerSpec(), aplicar: false })), { class: "pequeno" })),
    resultado);
  // Alternative paths to the "Create a system with the agent" hero (main screen).
  let creado = null;
  const conAgente = inicioConAgente({ conBoton: false, cabecera: false, alCrear: (idNuevo, r) => { creado = { id: idNuevo, conversacion: r.conversacion }; } });
  let modo = "esqueleto";
  const importar = modoImportar();
  conAgente.nodo.hidden = true;
  importar.nodo.hidden = true;
  esqueleto.hidden = false;
  // Assistant (1.5.26): four paths as large cards; all end in the same complete skeleton.
  const MODOS = [
    ["esqueleto", "cce.mode.skeleton", "cce.mode.skeleton_text", "mas"],
    ["importar", "cce.mode.import", "cce.mode.import_text", "subirArchivo"],
    ["agente", "cce.mode.agent", "cce.mode.agent_text", "chat"],
    ["spec", "cce.mode.spec", "cce.mode.spec_text", "editar"],
  ];
  const tarjetasModo = MODOS.map(([m, titleKey, textKey, ic]) => h("button", { type: "button", class: `modo-crear${m === modo ? " activo" : ""}`, "aria-pressed": String(m === modo), "data-modo": m,
    onclick: () => elegir(m) }, h("span", { class: "modo-crear-icono", "aria-hidden": "true" }, icon(ic)), h("b", { text: t(titleKey) }), h("span", { class: "tenue", text: t(textKey) })));
  const elegir = (m) => {
    modo = m;
    for (const b of tarjetasModo) { b.classList.toggle("activo", b.dataset.modo === m); b.setAttribute("aria-pressed", String(b.dataset.modo === m)); }
    conAgente.nodo.hidden = m !== "agente";
    esqueleto.hidden = m !== "esqueleto";
    desdeSpec.hidden = m !== "spec";
    importar.nodo.hidden = m !== "importar";
  };
  const barra = h("div", { class: "modos-crear", role: "group", "aria-label": t("cce.modes_aria") }, tarjetasModo);
  if (modoInicial !== "esqueleto") elegir(modoInicial);
  return dialog({ title: t("cce.dialog_title"), content: h("div", { class: "pila asistente-crear" },
    barra, esqueleto, importar.nodo, conAgente.nodo, desdeSpec), actions: [{ text: t("flows.from.create"), class: "primario", action: async () => {
    if (modo === "importar") {
      if (!importar.hayAlgo()) { notify(t("import.error.empty"), "mal"); return false; }
      return importar.crear();
    }
    if (modo === "agente") {
      const r = await conAgente.crear();
      return r && creado ? creado : false;   // if the agent asks something, the dialog stays open to answer
    }
    if (modo === "spec") {
      const r = await enviar("/api/catalog/generate", { spec: leerSpec(), aplicar: true });
      mostrar(r);
      if (!r.aplicado) { notify(t("cce.not_created"), "mal"); return false; }
      notify(t("flows.from.created"));
      return r.id;
    }
    await enviar("/api/catalog/create", { id: id.value.trim(), titulo: titulo.value.trim(), descripcion: descripcion.value.trim(), familia: familia.value,
      piezas: casillas.filter((c) => c.checked).map((c) => c.value) });
    notify(t("flows.from.created"));
    return id.value.trim();
  } }] });
}
