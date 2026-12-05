// Folder explorer served by the panel (the browser cannot read device paths on its own).

import { get, post, baseName } from "./api.js";
import { h, clear, dialog, badge, loading, notify, icon, pickMany } from "./ui.js";
import { t } from "./i18n/index.js";

function iconButton(name, title, action) {
  return h("button", { type: "button", class: "boton pequeno", title: title, "aria-label": title, onclick: action }, icon(name));
}

// Clickable path segments; on Windows the first one is the drive ("C:\").
function breadcrumbs(path, open) {
  const sep = path.includes("\\") ? "\\" : "/";
  const parts = path.split(sep).filter(Boolean);
  const root = sep === "/" ? "/" : parts.shift() + "\\";
  const nodes = [h("button", { type: "button", class: "miga", onclick: () => open(root) }, sep === "/" ? "/" : root)];
  let accumulated = root;
  parts.forEach((p, i) => {
    accumulated += (i === 0 || accumulated.endsWith(sep) ? "" : sep) + p;
    const destination = accumulated;
    if (i > 0 || sep !== "/") nodes.push(h("span", { class: "miga-sep", "aria-hidden": "true" }, "\u203A"));
    const last = i === parts.length - 1;
    nodes.push(h("button", { type: "button", class: "miga" + (last ? " actual" : ""), "aria-current": last ? "location" : null,
      onclick: last ? null : () => open(destination) }, p));
  });
  return nodes;
}

// Opens the explorer and resolves with the chosen path (or null).
export function pickFolder({ title = t("explorer.title"), yes = t("explorer.use_this"), initial } = {}) {
  let current = null;
  const crumbsBar = h("nav", { class: "migas-ruta", "aria-label": t("explorer.path_aria") });
  const upBtn = iconButton("arriba", t("explorer.up"), () => current?.padre && open(current.padre));
  const homeBtn = iconButton("inicio", t("explorer.home"), () => current && open(current.inicio));
  const list = h("ul", { class: "explorador-lista", role: "list" });
  const summary = h("div", { class: "explorador-resumen" });
  const manualPath = h("input", { type: "text", class: "explorador-escribir", placeholder: "/ruta/a/tu/proyecto", "aria-label": t("explorer.path_label"), hidden: true });
  const filter = h("input", { type: "search", class: "explorador-filtro", placeholder: t("explorer.filter_placeholder"), "aria-label": t("explorer.filter_aria") });
  const editBtn = iconButton("editar", t("explorer.edit_path"), () => setEditing(manualPath.hidden));

  function setEditing(yes) {
    manualPath.hidden = !yes;
    crumbsBar.hidden = yes;
    editBtn.setAttribute("aria-pressed", String(yes));
    if (yes) { manualPath.value = current?.ruta || ""; manualPath.focus(); manualPath.select(); }
  }

  function renderList() {
    const q = filter.value.trim().toLowerCase();
    const visible = current.carpetas.filter((c) => !q || c.nombre.toLowerCase().includes(q));
    if (!visible.length) {
      clear(list, h("li", { class: "explorador-vacio" }, current.carpetas.length ? t("explorer.no_match") : t("explorer.no_subfolders")));
      return;
    }
    clear(list, visible.map((c) => h("li", {},
      h("button", { type: "button", class: "explorador-fila", title: c.ruta, onclick: () => open(c.ruta) },
        icon("carpeta"), h("span", { class: "explorador-nombre", text: c.nombre }),
        c.uxyngraphar ? badge("uxyngraphar", "acento") : null, c.repo ? badge("git", "bien") : null,
        h("span", { class: "explorador-chevron" }, icon("siguiente"))))));
  }

  async function open(destination) {
    clear(list, h("li", { class: "explorador-vacio" }, loading()));
    try {
      current = await get("/api/projects/folders", destination ? { ruta: destination } : {});
    } catch (e) {
      notify(e.message, "mal");
      if (!current) clear(list);
      else renderList();
      return;
    }
    setEditing(false);
    filter.value = "";
    upBtn.disabled = !current.padre;
    homeBtn.disabled = current.ruta === current.inicio;
    clear(crumbsBar, breadcrumbs(current.ruta, open));
    crumbsBar.scrollLeft = crumbsBar.scrollWidth;
    const name = current.ruta.split(/[\\/]/).filter(Boolean).pop() || current.ruta;
    clear(summary, icon("carpeta"), h("div", { class: "espacio" },
      h("div", {}, t("explorer.will_add"), h("b", { text: name })),
      h("div", { class: "tenue", text: current.repo
        ? t("explorer.repo_note")
        : t("explorer.scan_note") })),
    current.repo ? badge("git", "bien") : null);
    renderList();
  }

  manualPath.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && manualPath.value.trim()) { e.preventDefault(); open(manualPath.value.trim()); }
    if (e.key === "Escape") { e.preventDefault(); setEditing(false); editBtn.focus(); }
  });
  filter.addEventListener("input", () => current && renderList());
  filter.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    list.querySelector(".explorador-fila")?.click();
  });

  const content = h("div", { class: "pila explorador" },
    h("div", { class: "explorador-barra" }, upBtn, homeBtn, crumbsBar, manualPath, editBtn, filter),
    list,
    summary);
  open(initial);
  return dialog({ title: title, content: content, actions: [{ text: yes, class: "primario", action: () => {
    const typed = manualPath.value.trim();
    return (!manualPath.hidden && typed && typed !== current?.ruta ? typed : current?.ruta) || false;
  } }] });
}

// Full "add projects" flow: pick a folder; if it is not a repo, offer the repos it contains.
export async function addProjects() {
  const folder = await pickFolder({ title: t("explorer.add_title"), yes: t("explorer.add_this") });
  if (!folder) return [];
  const info = await get("/api/projects/folders", { ruta: folder });
  if (info.repo) {
    const added = await post("/api/projects/add", { rutas: [info.ruta] });
    notify(t("explorer.added"));
    return added;
  }
  const found = await get("/api/projects/scan", { ruta: folder });
  const fresh = found.filter((p) => !p.registrado);
  if (!fresh.length) {
    const r = await dialog({ title: t("explorer.none_found_title"), content: h("p", { text: found.length
      ? t("explorer.all_listed") : t("explorer.not_repo") }),
      actions: found.length ? [] : [{ text: t("explorer.add_anyway"), class: "primario" }], cancel: found.length ? t("remove.ok") : t("common.cancel") });
    if (!r) return [];
    // a folder that is neither a repository nor has uxyngraphar: the server asks to confirm it with its name
    return post("/api/projects/add", { rutas: [info.ruta], confirmar: baseName(info.ruta) });
  }
  const options = fresh.map((p) => ({ value: p.ruta, title: p.nombre, detail: p.ruta + (p.uxyngraphar ? t("explorer.already_uxyn") : "") }));
  const selection = pickMany(options, options.map((o) => o.value));
  const paths = await dialog({ title: t("explorer.found_count", { count: fresh.length }), content: h("div", { class: "pila" },
    h("p", { text: t("explorer.pick_text") }), selection.node),
    actions: [{ text: t("explorer.add_selected"), class: "primario", action: () => selection.values() }] });
  if (!paths || !paths.length) return [];
  const added = await post("/api/projects/add", { rutas: paths });
  notify(t("explorer.added_count", { count: added.length }));
  return added;
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { pickFolder as elegirCarpeta, addProjects as agregarProyectos };
