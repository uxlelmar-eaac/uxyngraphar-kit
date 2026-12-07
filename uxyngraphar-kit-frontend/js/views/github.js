// GitHub backup (Connections > GitHub and the one of each system) and the "push uxyngraphar to git"
// switch of a project. The token never comes back from the server: only its last 4 characters.
// Without a new token the stored one is kept.

import { get, post } from "../api.js";
import { getLocale, t } from "../i18n/index.js";
import { h, button, badge, notify, confirm, dialog, clear } from "../ui.js";

const formatDate = (iso) => (iso ? new Date(iso).toLocaleString(getLocale(), { dateStyle: "medium", timeStyle: "short" }) : "");
export const GENERAL = "general";

// Badge and sentence of the last backup.
export function backupStatus(est) {
  if (!est || !est.intento) return { badge: badge(t("github.none_yet")), text: t("github.none_yet_text") };
  if (est.resultado === "error") {
    return { badge: badge(t("github.error_badge"), "mal"), text: t("github.failed_at", { date: formatDate(est.intento), error: est.error }) };
  }
  return { badge: badge(t("github.up_to_date_badge"), "bien"),
    text: t("github.last_backup", { date: formatDate(est.ultimo_ok) }) + (est.resultado === "sin_cambios" ? t("github.no_changes") : ".") };
}

// GitHub page to create the token ready to use: name, description, expiry (1 year) and the
// "Contents: Read and write" permission (and the repository owner if the URL was pasted). GitHub does
// not let the repository be pre-ticked from the URL: the person picks it in "Repository access >
// Only select repositories". Same as the kit's `url_token`.
const REPO_URL = /^(?:https?:\/\/)?(?:www\.)?(?:git@)?github\.com[/:]([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+?)(?:\.git)?\/?$/;
export function tokenUrl(repo, target = GENERAL) {
  const m = REPO_URL.exec(String(repo || "").trim());
  const [owner, name] = m ? [m[1], m[2]] : ["", ""];
  const today = new Date().toISOString().slice(0, 10);
  const base = `uxyngraphar ${name || (target === GENERAL ? t("github.url_token.backup_word") : target)}`;
  const q = new URLSearchParams({
    name: `${base.slice(0, 40 - today.length - 1)} ${today}`,
    description: `${name ? t("github.url_token.desc_repo", { owner: owner, repo: name }) : t("github.url_token.desc_plain")}${t("github.url_token.desc_suffix")}`,
    expires_in: "366",
    contents: "write",
    metadata: "read",
  });
  if (owner) q.set("target_name", owner);
  return `https://github.com/settings/personal-access-tokens/new?${q.toString().replace(/\+/g, "%20")}`;
}

// Token help: button to GitHub, 3 steps and the warning to give access only to that repository.
function tokenHelp(url, target) {
  const link = h("a", { class: "boton pequeno", target: "_blank", rel: "noopener noreferrer", text: t("github.create_token") });
  const repoText = h("b");
  const update = () => {
    link.href = tokenUrl(url.value, target);
    const m = REPO_URL.exec(url.value.trim());
    repoText.textContent = m ? `${m[1]}/${m[2]}` : t("github.repo_fallback");
  };
  url.addEventListener("input", update);
  update();
  return h("div", { class: "pila" },
    h("div", { class: "fila" }, link,
      h("span", { class: "tenue", text: t("github.token_url_hint") })),
    h("ol", { class: "tenue" },
      h("li", {}, t("github.step1_pre"), repoText, t("github.step1_post")),
      h("li", { text: t("github.step2") })),
    h("div", { class: "banda aviso", role: "note", style: "display:block" },
      h("b", { text: t("github.recommended") }),
      t("github.recommended_text")));
}

// Form of one target: "general" or a system id. `onChange` runs after saving, removing or backing up.
export function githubForm({ target = GENERAL, cfg, estado, frecuencias, alCambiar: onChange }) {
  const isGeneral = target === GENERAL;
  const url = h("input", { type: "url", value: cfg?.repo || "", placeholder: "https://github.com/tu-usuario/mis-sistemas",
    "aria-label": t("github.repo_url_aria"), autocomplete: "off", spellcheck: "false" });
  const token = h("input", { type: "password", value: "", autocomplete: "new-password", "aria-label": t("github.token_aria"),
    placeholder: cfg?.token_guardado ? t("github.token_saved", { chars: cfg.token_final || "\u00B7\u00B7\u00B7\u00B7" }) : "github_pat_\u2026" });
  const frequency = h("select", { "aria-label": t("github.frequency_aria") },
    (frecuencias || []).map((f) => h("option", { value: f.id, text: f.nombre, selected: (cfg?.frecuencia || "cambio") === f.id })));
  const connection = h("div", { "aria-live": "polite" });
  const result = h("div");
  const renderStatus = (est) => {
    const e = backupStatus(est);
    clear(result, h("div", { class: "fila" }, e.badge, h("span", { class: "tenue", text: e.text }),
      est?.url ? h("a", { href: est.url, target: "_blank", rel: "noopener noreferrer", text: t("github.view_on_github") }) : null));
  };
  if (cfg) renderStatus(estado);

  // Result of "Test connection" kept on screen (not just a fading notice): what happened and what to do.
  const renderConnection = (r, error) => clear(connection, error
    ? h("div", { class: "banda mal", role: "alert", style: "display:block" }, h("b", { text: t("github.test_fail") }), error)
    : h("div", { class: `banda ${r.aviso ? "aviso" : "bien"}`, style: "display:block" },
      h("b", { text: t("github.test_ok", { repo: r.repo }) }),
      t("github.test_detail", { visibility: r.privado ? t("github.private") : t("github.public"), access: r.escritura ? t("github.can_write") : t("github.can_read") }),
      r.aviso ? ` ${r.aviso}` : ""));
  const payload = () => ({ destino: target, repo: url.value.trim(), token: token.value.trim(), frecuencia: frequency.value });
  const check = async (body) => {
    try {
      renderConnection(await post("/api/github/test", body));
      return true;
    } catch (e) {
      renderConnection(null, e.message);
      return false;
    }
  };
  const save = async () => {
    if (!url.value.trim()) return notify(t("github.need_repo_url"), "mal");
    if (!cfg?.token_guardado && !token.value.trim()) return notify(t("github.need_token"), "mal");
    await post("/api/github/save", payload());
    token.value = "";
    const ok = await check({ destino: target });   // with what was just saved
    notify(ok ? t("github.saved_ok") : t("github.saved_bad_conn"), ok ? "bien" : "mal");
    if (ok) onChange?.();
  };
  const test = async () => {
    if (!url.value.trim()) return notify(t("github.need_repo_url"), "mal");
    if (!cfg?.token_guardado && !token.value.trim()) return notify(t("github.need_token"), "mal");
    await check(payload());
  };
  const backupNow = async () => {
    try {
      const r = await post("/api/github/backup", { destino: target });
      notify(r.commit ? t("github.backup_done", { count: r.cambiados }) : t("github.backup_no_changes"), "bien");
      if (r.omitidos?.length) notify(t("github.skipped", { list: r.omitidos.join(", ") }));
    } catch (e) { notify(e.message, "mal"); }
    onChange?.();
  };
  const remove = async () => {
    const ok = await confirm({ title: isGeneral ? t("github.remove_title") : t("github.back_to_general_title"),
      text: isGeneral ? t("github.remove_text") : t("github.back_to_general_text"),
      yes: isGeneral ? t("agents.remove") : t("github.use_general_yes"), danger: isGeneral });
    if (!ok) return;
    await post("/api/github/remove", { destino: target });
    notify(isGeneral ? t("github.removed") : t("github.back_to_general_done"));
    onChange?.();
  };

  return h("div", { class: "pila" },
    h("label", { class: "campo" }, t("github.repo_label"), url,
      h("span", { class: "tenue", text: isGeneral ? t("github.repo_hint_general") : t("github.repo_hint_system") })),
    tokenHelp(url, target),
    h("label", { class: "campo" }, t("github.token_label"), token,
      h("span", { class: "tenue", text: t("github.token_stored_hint") })),
    h("label", { class: "campo" }, t("github.when_label"), frequency),
    h("div", { class: "acciones" },
      button(t("common.save"), save, { class: "primario pequeno" }),
      button(t("github.test_connection"), test, { class: "pequeno" }),
      cfg ? button(t("github.backup_now"), backupNow, { class: "pequeno", icono: "subir" }) : null,
      cfg ? button(isGeneral ? t("agents.remove") : t("github.use_general_cfg"), remove, { class: isGeneral ? "peligro pequeno" : "pequeno fantasma" }) : null),
    connection,
    result);
}

// Dialog with a system's own backup (menu of "My systems").
export async function systemGithubDialog(id, title) {
  const body = h("div", { class: "pila" });
  const render = async () => {
    const c = await get("/api/github");
    const own = c.sistemas[id];
    clear(body,
      h("div", { class: "banda acento", style: "display:block" }, own
        ? t("github.system_own_repo")
        : c.general ? t("github.general_now", { repo: c.general.repo }) : t("github.no_general")),
      githubForm({ target: id, cfg: own ? { ...own } : null, estado: own?.estado, frecuencias: c.frecuencias, alCambiar: render }));
  };
  await render();
  await dialog({ title: t("github.system_dialog_title", { name: title || id }), content: body, cancel: t("common.close") });
}

// "GitHub" section of Connections: the general backup and the list of systems with their own repository.
export async function githubSectionView({ recargar: reload }) {
  const c = await get("/api/github");
  const ownSystems = Object.entries(c.sistemas);
  return h("div", { class: "tarjeta pila" },
    h("div", { class: "fila separada" }, h("h2", { text: "GitHub" }),
      c.general ? badge(t("github.connected_badge"), "bien") : badge(t("github.unconfigured_badge"), "nota")),
    h("p", { class: "tenue", text: t("github.section_text") }),
    githubForm({ target: GENERAL, cfg: c.general, estado: c.estado_general, frecuencias: c.frecuencias, alCambiar: reload }),
    h("details", {}, h("summary", { text: ownSystems.length ? t("github.own_systems_count", { count: ownSystems.length }) : t("github.own_systems") }),
      h("p", { class: "tenue", text: t("github.own_systems_hint") }),
      ownSystems.length ? h("ul", { class: "lista" }, ownSystems.map(([id, p]) => h("li", { class: "fila separada" },
        h("span", {}, h("b", { text: id }), h("span", { class: "tenue", text: ` \u00B7 ${p.repo}` })),
        h("div", { class: "fila" }, backupStatus(p.estado).badge,
          button(t("github.configure"), async () => { await systemGithubDialog(id, id); reload(); }, { class: "pequeno" }))))) : null),
    h("p", { class: "tenue", text: t("github.scheduled_note") }));
}

// Project switch: "Push uxyngraphar to git".
export async function gitSwitch(path, registered) {
  let est;
  try { est = await get("/api/repo/git", { repo: path }); } catch { return null; }
  const box = h("input", { type: "checkbox", role: "switch", checked: !est.ignorado, disabled: !registered,
    "aria-label": t("github.git_switch_aria", { folder: est.carpeta }) });
  const detail = h("span", { class: "tenue" });
  const render = () => {
    box.checked = !est.ignorado;
    detail.textContent = est.ignorado ? t("github.git_ignored", { folder: est.carpeta, file: est.archivo }) : t("github.git_included", { folder: est.carpeta });
  };
  render();
  box.addEventListener("change", async () => {
    const ignore = !box.checked;
    box.disabled = true;
    try {
      est = await post("/api/repo/git", { repo: path, ignorar: ignore });
      if (ignore && est.seguidos) {
        const ok = await confirm({ title: t("github.git_had_files_title"),
          text: t("github.git_had_files_text", { count: est.seguidos, folder: est.carpeta }),
          yes: t("github.git_untrack_yes") });
        if (ok) est = await post("/api/repo/git", { repo: path, ignorar: true, dejar_de_seguir: true });
      }
      notify(ignore ? t("github.git_will_ignore", { folder: est.carpeta }) : t("github.git_will_include", { folder: est.carpeta }), "bien");
    } catch (e) {
      notify(e.message, "mal");
    } finally {
      box.disabled = !registered;
      render();
    }
  });
  return h("label", { class: "interruptor fuerte", title: registered ? "" : t("github.git_switch_hint") },
    box, h("span", { text: t("github.git_switch_label") }), detail);
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export {
  backupStatus as estadoRespaldo, tokenUrl as urlToken, githubForm as formularioGithub,
  systemGithubDialog as dialogoGithubSistema, githubSectionView as seccionGithub, gitSwitch as interruptorGit,
};
