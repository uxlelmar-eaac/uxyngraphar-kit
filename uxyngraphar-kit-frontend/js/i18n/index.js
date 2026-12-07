// Panel client i18n runtime (XSS-safe text interpolation via textContent/setAttribute).
import { FALLBACK_STRINGS } from "./fallback.js";

let currentLocale = "es";
let supportedLocales = ["es", "en"];
let strings = { ...FALLBACK_STRINGS.es };

export function getLocale() {
  return currentLocale;
}

export function getSupportedLocales() {
  return [...supportedLocales];
}

function format(template, vars) {
  if (!vars) return template;
  return template.replace(/\{([a-zA-Z0-9_]+)\}/g, (match, name) => (
    Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : match
  ));
}

export function t(key, vars) {
  const raw = strings[key] ?? FALLBACK_STRINGS[currentLocale]?.[key] ?? FALLBACK_STRINGS.es[key] ?? key;
  return format(String(raw), vars);
}

export function applyDomI18n(root = document) {
  if (document.documentElement) document.documentElement.lang = currentLocale;
  const titleKey = document.querySelector("title")?.dataset?.i18n;
  if (titleKey) document.title = t(titleKey);
  for (const el of root.querySelectorAll("[data-i18n]")) {
    el.textContent = t(el.dataset.i18n);
  }
  for (const el of root.querySelectorAll("[data-i18n-title]")) {
    el.setAttribute("title", t(el.dataset.i18nTitle));
  }
  for (const el of root.querySelectorAll("[data-i18n-aria]")) {
    el.setAttribute("aria-label", t(el.dataset.i18nAria));
  }
  for (const el of root.querySelectorAll("[data-i18n-placeholder]")) {
    el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder));
  }
}

export async function initI18n(requestedLang = "") {
  try {
    const query = requestedLang ? `?lang=${encodeURIComponent(requestedLang)}` : "";
    const r = await fetch(`/api/i18n${query}`, { credentials: "same-origin" });
    if (r.ok) {
      const body = await r.json();
      const data = body?.ok || body;
      if (data?.lang) currentLocale = data.lang;
      if (Array.isArray(data?.supported) && data.supported.length) supportedLocales = data.supported;
      if (data?.strings && typeof data.strings === "object") {
        strings = { ...(FALLBACK_STRINGS[currentLocale] || FALLBACK_STRINGS.es), ...data.strings };
      }
    }
  } catch {
    const nav = (navigator.language || "es").slice(0, 2).toLowerCase();
    currentLocale = FALLBACK_STRINGS[nav] ? nav : "es";
    strings = { ...(FALLBACK_STRINGS[currentLocale] || FALLBACK_STRINGS.es) };
  }
  applyDomI18n();
  return currentLocale;
}

export async function setLocale(lang) {
  const r = await fetch("/api/settings/lang", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lang }),
    credentials: "same-origin",
  });
  if (!r.ok) return false;
  const body = await r.json();
  const data = body?.ok || body;
  if (data?.lang) currentLocale = data.lang;
  if (Array.isArray(data?.supported) && data.supported.length) supportedLocales = data.supported;
  if (data?.strings && typeof data.strings === "object") {
    strings = { ...(FALLBACK_STRINGS[currentLocale] || FALLBACK_STRINGS.es), ...data.strings };
  }
  applyDomI18n();
  return true;
}
