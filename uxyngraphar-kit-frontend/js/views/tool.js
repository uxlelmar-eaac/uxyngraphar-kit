// Tool and settings: version, update uxyngraphar and the systems of every project, saved versions,
// shortcuts and uninstall.

import { get, post, waitForServer, baseName } from "../api.js";
import { t } from "../i18n/index.js";
import { h, clear, header, button, badge, notify, confirm, dialog } from "../ui.js";

const AFTER_UPDATE = "uxyn-tras-actualizar";

export async function vista() {
  const info = await get("/api/tool");
  const versionState = h("div", { class: "pila" }, h("div", { class: "cargando" }, t("tool.version.checking")));
  const output = h("pre", { hidden: true, "aria-live": "polite" });

  async function checkLatest(force) {
    const u = await get("/api/tool/latest", force ? { forzar: 1 } : {});
    if (u.hay_nueva) {
      clear(versionState, h("div", { class: "banda acento" }, h("b", { text: t("tool.version.new", { version: u.ultima }) }), h("span", { class: "espacio" }),
        button(t("tool.version.update_to", { version: u.ultima }), () => updateTo(""), { class: "primario", icono: "descargar" })));
    } else if (u.error) {
      clear(versionState, h("div", { class: "banda aviso" }, t("tool.version.check_failed"), h("span", { class: "espacio" }),
        button(t("common.retry"), () => checkLatest(true), { class: "pequeno" })));
    } else {
      clear(versionState, h("div", { class: "banda bien" }, t("tool.version.up_to_date", { version: u.actual }), h("span", { class: "espacio" }),
        button(t("tool.version.check_again"), () => checkLatest(true), { class: "pequeno" })));
    }
  }

  async function follow(progress) {
    output.hidden = false;
    let p = progress;
    while (p.estado === "en_curso") {
      output.textContent = p.lineas.join("\n");
      output.scrollTop = output.scrollHeight;
      await new Promise((r) => setTimeout(r, 1000));
      p = await get("/api/tool/progress");
    }
    output.textContent = p.lineas.join("\n");
    if (p.estado === "error") throw new Error(t("tool.update.incomplete"));
    if (!p.reiniciar) { notify(t("tool.update.already_active")); return; }
    clear(versionState, h("div", { class: "cargando" }, h("span", { class: "giro" }), t("tool.update.restarting", { version: p.version })));
    sessionStorage.setItem(AFTER_UPDATE, p.version);
    await post("/api/restart");
    if (await waitForServer()) location.reload();
    else throw new Error(t("tool.update.no_boot"));
  }

  const updateTo = async (version) => follow(await post("/api/tool/update", { version }));
  const useVersion = (v) => async () => {
    if (!(await confirm({ title: t("tool.use.title", { version: v }), text: t("tool.use.text"), yes: t("tool.use.yes") }))) return;
    await follow(await post("/api/tool/use", { version: v }));
  };

  const justUpdated = sessionStorage.getItem(AFTER_UPDATE);
  sessionStorage.removeItem(AFTER_UPDATE);
  if (info.instalada) checkLatest(false).catch(() => {});
  else clear(versionState, h("div", { class: "banda aviso" }, t("tool.repo_copy")));

  return h("div", {},
    header(t("tool.title"), t("tool.subtitle")),
    justUpdated ? h("div", { class: "banda bien", style: "margin-bottom:16px" }, h("b", { text: t("tool.just_updated", { version: justUpdated }) }),
      t("tool.just_updated_hint"), h("span", { class: "espacio" }), button(t("tool.update_all_projects"), updateProjects, { class: "primario" })) : null,
    h("div", { class: "tarjeta pila" }, h("div", { class: "fila separada" }, h("h2", { text: t("tool.version_title") }), badge(info.version, "acento")), versionState, output),
    await accountCard(),
    await libraryCard(),
    h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.projects_systems_title") }),
      h("p", { class: "tenue", text: t("tool.projects_systems_text") }),
      h("div", {}, button(t("tool.update_all_projects"), updateProjects, { icono: "descargar" }))),
    info.instalada && info.anterior && info.anterior !== info.activa ? h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.trouble_title") }),
      h("p", { class: "tenue", text: t("tool.previous_text", { version: info.anterior }) }),
      h("div", {}, button(t("tool.previous_button", { version: info.anterior }), backToPrevious, { icono: "deshacer" }))) : null,
    info.guardadas.length > 1 ? h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.saved_title") }),
      h("p", { class: "tenue", text: t("tool.saved_text") }),
      h("ul", { class: "lista" }, info.guardadas.map((v) => h("li", {}, h("span", { class: "espacio", text: v }),
        v === info.activa ? badge(t("tool.active_badge"), "bien") : button(t("tool.use_this"), useVersion(v), { class: "pequeno" }))))) : null,
    h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.repair_title") }),
      h("p", { class: "tenue", text: t("tool.repair_text") }),
      h("div", { class: "fila" }, button(t("tool.repair_tool"), () => repair(false)), button(t("tool.repair_both"), () => repair(true)))),
    await shortcutsCard(),
    await historyCard(),
    h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.folder_title") }), h("p", {}, h("code", { text: info.carpeta })),
      h("p", { class: "tenue", text: t("tool.folder_text") })),
    h("div", { class: "tarjeta pila", style: "border-color:var(--mal)" }, h("h2", { text: t("tool.uninstall_title") }),
      h("p", { class: "tenue", text: t("tool.uninstall_text") }),
      h("div", {}, button(t("tool.uninstall_button"), uninstallFlow, { class: "peligro" }))));

  async function backToPrevious() {
    if (!(await confirm({ title: t("tool.previous_title", { version: info.anterior }), text: t("tool.previous_confirm_text"), yes: t("tool.previous_yes") }))) return;
    await follow(await post("/api/tool/previous"));
  }

  async function repair(withProjects) {
    const r = await post("/api/tool/repair", { proyectos: withProjects });
    const rows = [...r.hechos.map((x) => ["bien", x]), ...r.problemas.map((x) => ["mal", x]),
      ...(r.proyectos || []).map((p) => [p.error ? "mal" : "bien", `${baseName(p.ruta)}: ${p.error || p.hechos.join("; ") || t("tool.repair_healthy")}`])];
    await dialog({ title: t("tool.repair_done_title"), cancel: t("common.close"), content: rows.length
      ? h("ul", { class: "lista" }, rows.map(([kind, text]) => h("li", {}, badge(kind === "bien" ? t("tool.repair.badge_ok") : t("tool.repair.badge_problem"), kind), h("span", { text }))))
      : h("p", { text: t("tool.repair_ok") }) });
  }

  async function uninstallFlow() {
    const scopes = [
      ["herramienta", "tool.uninstall.scope_tool", "tool.uninstall.scope_tool_text"],
      ["proyectos", "tool.uninstall.scope_projects", "tool.uninstall.scope_projects_text"],
      ["todo", "tool.uninstall.scope_all", "tool.uninstall.scope_all_text"],
      ["accesos", "tool.uninstall.scope_shortcuts", "tool.uninstall.scope_shortcuts_text"],
    ];
    const radios = scopes.map(([value], i) => h("input", { type: "radio", name: "alcance", value: value, checked: i === 0 }));
    const projects = await get("/api/projects").catch(() => []);
    const boxes = projects.map((p) => h("input", { type: "checkbox", value: p.ruta, checked: true }));
    const projectsZone = h("div", { class: "pila", hidden: true }, h("b", { text: t("tool.uninstall.projects") }),
      projects.length ? h("ul", { class: "lista desplazable" }, projects.map((p, i) => h("li", {}, h("label", { class: "casilla", style: "flex:1" }, boxes[i],
        h("span", {}, h("b", { text: p.nombre }), h("div", { class: "tenue", text: p.ruta }))))))
        : h("p", { class: "tenue", text: t("tool.uninstall.no_projects") }));
    const workBox = h("input", { type: "checkbox" });
    const workZone = h("label", { class: "casilla", hidden: true }, workBox, h("span", { text: t("tool.uninstall.work_box") }));
    const picked = () => radios.find((r) => r.checked).value;
    const refresh = () => {
      projectsZone.hidden = picked() !== "proyectos";
      workZone.hidden = !["todo", "proyectos"].includes(picked());
    };
    radios.forEach((r) => r.addEventListener("change", refresh));
    const content = h("div", { class: "pila" },
      h("ul", { class: "lista" }, scopes.map(([, titleKey, textKey], i) => h("li", {}, h("label", { class: "casilla", style: "flex:1" }, radios[i],
        h("span", {}, h("b", { text: t(titleKey) }), h("div", { class: "tenue", text: t(textKey) })))))),
      projectsZone, workZone);
    const request = await dialog({ title: t("tool.uninstall_title"), content, actions: [{ text: t("tool.uninstall.preview_button"), class: "primario", action: () => ({
      alcance: picked(), rutas: picked() === "proyectos" ? boxes.filter((b) => b.checked).map((b) => b.value) : [], con_trabajo: workBox.checked }) }] });
    if (!request) return;
    if (request.alcance === "proyectos" && !request.rutas.length) return notify(t("tool.uninstall.none_picked"), "mal");
    const plan = await post("/api/tool/uninstall", { ...request, simular: true });
    const ownSystems = plan.catalogo || [];
    const deleteOwn = h("input", { type: "checkbox" });
    const sure = await dialog({ title: t("tool.uninstall.confirm_title"), content: h("div", { class: "pila" },
      h("pre", { text: plan.texto, style: "max-height:50vh;overflow:auto" }),
      ownSystems.length ? h("label", { class: "casilla" }, deleteOwn,
        h("span", { text: t("tool.uninstall.delete_own", { count: ownSystems.length }) })) : null),
      actions: [{ text: t("tool.uninstall.confirm_button"), class: "peligro lleno" }] });
    if (!sure) return;
    if (ownSystems.length && !deleteOwn.checked) {
      return notify(t("tool.uninstall.nothing_removed"), "mal");
    }
    request.con_catalogo = ownSystems.length > 0;
    const report = await post("/api/tool/uninstall", request);
    if (["todo", "herramienta"].includes(request.alcance)) {
      document.querySelector("#desconectado h2").textContent = report.pendiente.length ? t("tool.uninstall.done_warnings") : t("tool.uninstall.done");
      document.querySelector("#desconectado p").textContent = report.texto;
      document.getElementById("desconectado").hidden = false;
      return;
    }
    await dialog({ title: t("tool.uninstall.done_title"), cancel: t("common.close"), content: h("pre", { text: report.texto, style: "max-height:50vh;overflow:auto" }) });
    location.reload();
  }
}

export async function updateProjects() {
  const results = await post("/api/tool/projects");
  if (!results.length) return notify(t("tool.uninstall.no_projects"));
  await dialog({ title: t("tool.projects_updated_title"), cancel: t("common.close"), content: h("ul", { class: "lista" }, results.map((r) => h("li", {},
    h("b", { class: "espacio", text: baseName(r.ruta) }),
    r.error ? h("span", { class: "insignia mal", text: r.error }) : badge(r.actualizados.length ? t("tool.projects_updated_count", { count: r.actualizados.length }) : t("tool.projects_up_to_date"), "bien")))) });
}

// `tarjetaAccesos`: legacy Spanish name still imported by welcome.js until its next touch-up.
export async function shortcutsCard({ title = t("tool.shortcuts_title"), description = t("tool.shortcuts_exp"), markByDefault = false } = {}) {
  const data = await get("/api/shortcuts");
  const zone = h("div", { class: "tarjeta pila" });
  const render = (d) => {
    const none = !d.disponibles.some((a) => a.creado);
    const boxes = d.disponibles.map((a) => h("input", { type: "checkbox", value: a.tipo, disabled: !a.posible,
      checked: a.creado || (markByDefault && none && a.posible && a.tipo === "menu") }));
    clear(zone, h("h2", { text: title }), h("p", { class: "tenue", text: description }),
      !d.lanzador ? h("div", { class: "banda aviso", text: t("tool.shortcuts.need_install") }) : null,
      h("ul", { class: "lista" }, d.disponibles.map((a, i) => h("li", { style: "flex-direction:column;align-items:stretch" },
        h("label", { class: "casilla" }, boxes[i], h("span", {}, h("b", { text: a.etiqueta }), a.creado ? " " : null, a.creado ? badge(t("tool.shortcuts.created"), "bien") : null)),
        a.nota ? h("div", { class: "tenue", text: a.nota }) : null))),
      h("div", {}, button(t("tool.shortcuts.save"), async () => {
        const r = await post("/api/shortcuts", { tipos: boxes.filter((c) => c.checked && !c.disabled).map((c) => c.value) });
        (r.avisos || []).forEach((a) => notify(a));
        notify(t("tool.shortcuts.saved"));
        render(r);
      }, { class: "primario" })));
  };
  render(data);
  return zone;
}


// History: the latest actions that changed something (registros/acciones.jsonl), from the CLI or the panel.
async function historyCard() {
  const actions = await get("/api/history", { limite: 30 }).catch(() => []);
  const row = (a) => h("li", {}, badge(a.resultado === "ok" ? "ok" : "error", a.resultado === "ok" ? "bien" : "mal"),
    h("span", { class: "espacio", text: `${a.fecha.replace("T", " ")} ${t("tool.history.sep")} ${a.accion}${a.proyecto ? ` ${t("tool.history.sep")} ` + baseName(a.proyecto) : ""}${a.ids?.length ? ` ${t("tool.history.sep")} ` + a.ids.join(", ") : ""}${a.error ? ` ${t("tool.history.sep")} ` + a.error : ""}` }),
    h("span", { class: "tenue", text: a.origen }));
  return h("div", { class: "tarjeta pila" }, h("h2", { text: t("tool.history_title") }),
    h("p", { class: "tenue", text: t("tool.history_text") }),
    actions.length ? h("ul", { class: "lista desplazable" }, actions.map(row)) : h("p", { class: "tenue", text: t("tool.history_empty") }));
}


// Account (K01): connects this device with your uxyngraphar account without copying tokens (device flow).
export async function accountCard() {
  const zone = h("div", { class: "tarjeta pila" });
  let cancelled = false;

  async function render(check = true) {
    const c = await get("/api/account", check ? { comprobar: 1 } : {});
    const title = h("div", { class: "fila separada" }, h("h2", { text: t("tool.account_title") }),
      c.tipo === "sesion" ? badge(c.valida === false ? t("tool.account.badge_expired") : `@${c.usuario || "?"}`, c.valida === false ? "mal" : "bien") : null);
    if (c.tipo === "sesion" && c.valida !== false) {
      clear(zone, title,
        h("p", { class: "tenue", text: t("tool.account.connected", { device: c.equipo ? ` (\u00AB${c.equipo}\u00BB)` : "" }) }),
        c.error ? h("div", { class: "banda aviso", text: t("tool.account.offline", { error: c.error }) }) : null,
        h("div", { class: "fila" }, button(t("tool.account.logout_device"), signOut, { class: "peligro" })));
      return;
    }
    if (c.tipo === "publicacion") {
      clear(zone, title,
        h("p", { class: "tenue", text: t("tool.account.token_text") }),
        h("div", { class: "fila" }, button(t("tool.account.sign_in"), startLogin, { class: "primario" })));
      return;
    }
    clear(zone, title,
      h("p", { class: "tenue", text: c.valida === false
        ? t("tool.account.expired_text")
        : t("tool.account.connect_text") }),
      c.error ? h("div", { class: "banda aviso", text: c.error }) : null,
      h("div", { class: "fila" }, button(t("tool.account.sign_in"), startLogin, { class: "primario" })));
  }

  async function startLogin() {
    const data = await post("/api/account/login", {});
    cancelled = false;
    clear(zone, h("h2", { text: t("tool.account.approve_title") }),
      h("p", {}, t("tool.account.your_code"), h("b", { class: "codigo-grande", text: data.codigo_usuario })),
      h("p", { class: "tenue", text: t("tool.account.approve_text") }),
      h("div", { class: "fila" },
        h("a", { class: "boton primario", href: data.url_completa, target: "_blank", rel: "noopener noreferrer", text: t("tool.account.open_browser") }),
        button(t("common.cancel"), () => { cancelled = true; render(false); })),
      h("div", { class: "cargando" }, h("span", { class: "giro" }), t("tool.account.waiting")));
    let interval = Math.max(1, data.intervalo || 5) * 1000;
    const deadline = Date.now() + (data.caduca_en || 600) * 1000;
    while (!cancelled && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, interval));
      if (cancelled) return;
      const r = await post("/api/account/lookup", { codigo_dispositivo: data.codigo_dispositivo });
      if (r.estado === "aprobado") {
        notify(t("tool.account.approved", { user: r.usuario || "?" }));
        return render(false);
      }
      if (r.estado === "lento") interval += 5000;
      if (r.estado === "denegado") { notify(t("tool.account.denied"), "mal"); return render(false); }
      if (r.estado === "caducado") break;
    }
    if (!cancelled) { notify(t("tool.account.code_expired"), "mal"); render(false); }
  }

  async function signOut() {
    if (!(await confirm({ title: t("tool.account.logout_device"), text: t("tool.account.logout_text"), yes: t("tool.account.logout_yes") }))) return;
    const r = await post("/api/account/logout", {});
    notify(r.revocada ? t("tool.account.logged_out") : t("tool.account.logged_out_offline"));
    render(false);
  }

  await render(true).catch((e) => clear(zone, h("h2", { text: t("tool.account_title") }), h("div", { class: "banda aviso", text: String(e.message || e) })));
  return zone;
}


// My library (ADR 0012): obtained, purchased and own systems, downloaded to the cache. Never touches projects.
const ORIGIN_LABELS = { gratis: "tool.library.origin.free", compra: "tool.library.origin.purchase", regalo: "tool.library.origin.gift", propio: "tool.library.origin.own" };

export async function libraryCard() {
  const zone = h("div", { class: "tarjeta pila" });

  function row(s) {
    return h("li", { class: "fila separada" },
      h("span", {}, h("b", { text: s.titulo || s.id }), h("span", { class: "tenue", text: ` ${s.editor}/${s.id}${s.version ? ` \u00B7 ${s.version}` : ""}` })),
      h("span", { class: "fila" },
        s.origen && s.origen !== "gratis" ? badge(ORIGIN_LABELS[s.origen] ? t(ORIGIN_LABELS[s.origen]) : s.origen, s.origen === "propio" ? "acento" : "bien") : null,
        s.privado ? badge(t("tool.library.private")) : null,
        badge(s.traido ? t("tool.library.downloaded") : t("tool.library.pending"), s.traido ? "bien" : "aviso")));
  }

  async function render() {
    const b = await get("/api/library");
    const title = h("div", { class: "fila separada" }, h("h2", { text: t("tool.library_title") }),
      b.en_curso ? badge(t("tool.library.syncing"), "acento") : b.sistemas.length ? badge(t("tool.library.count", { count: b.sistemas.length })) : null);
    if (!b.sesion) {
      clear(zone, title, h("p", { class: "tenue", text: t("tool.library.no_session") }));
      return;
    }
    const r = b.resultado;
    clear(zone, title,
      h("p", { class: "tenue", text: t("tool.library.text") }),
      b.error ? h("div", { class: "banda aviso", text: t("tool.library.sync_error", { error: b.error }) }) : null,
      r && r.fallidos && r.fallidos.length ? h("div", { class: "banda mal", text: t("tool.library.failed", { list: r.fallidos.map((f) => `${f.ref} (${f.error})`).join("; ") }) }) : null,
      b.sistemas.length ? h("ul", { class: "lista desplazable" }, b.sistemas.map(row))
        : h("p", { class: "tenue", text: b.en_curso ? t("tool.library.consulting") : t("tool.library.empty") }),
      b.en_curso ? null : h("div", { class: "fila" }, button(t("tool.library.sync_now"), syncNow, { icono: "descargar" })));
    if (b.en_curso) setTimeout(() => render().catch(() => {}), 1500);
  }

  async function syncNow() {
    await post("/api/library/sync", {});
    await render();
  }

  await render().catch((e) => clear(zone, h("h2", { text: t("tool.library_title") }), h("div", { class: "banda aviso", text: String(e.message || e) })));
  return zone;
}

// Spanish aliases (1.x compatibility): still imported by welcome.js.
export { shortcutsCard as tarjetaAccesos, updateProjects as actualizarProyectos, accountCard as tarjetaCuenta, libraryCard as tarjetaBiblioteca };
