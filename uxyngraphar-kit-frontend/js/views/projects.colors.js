// Color palette for project folders.

import { h } from "../ui.js";
import { t } from "../i18n/index.js";

// Color ids are the CSS class vocabulary (`color-<id>`) and stored data; only the labels translate.
export const COLORS = [
  ["oro", "projects.color.oro", "#c9a800"],
  ["ambar", "projects.color.ambar", "#f59e0b"],
  ["naranja", "projects.color.naranja", "#ea580c"],
  ["coral", "projects.color.coral", "#fb7185"],
  ["rojo", "projects.color.rojo", "#dc2626"],
  ["rosa", "projects.color.rosa", "#ec4899"],
  ["magenta", "projects.color.magenta", "#d946ef"],
  ["morado", "projects.color.morado", "#9333ea"],
  ["violeta", "projects.color.violeta", "#6366f1"],
  ["azul", "projects.color.azul", "#3b82f6"],
  ["celeste", "projects.color.celeste", "#0ea5e9"],
  ["cian", "projects.color.cian", "#06b6d4"],
  ["turquesa", "projects.color.turquesa", "#14b8a6"],
  ["verde", "projects.color.verde", "#10b981"],
  ["lima", "projects.color.lima", "#84cc16"],
  ["oliva", "projects.color.oliva", "#a3a322"],
  ["arena", "projects.color.arena", "#b8aa83"],
  ["gris", "projects.color.gris", "#78766e"],
];

const HEX_RE = /^#[0-9a-f]{6}$/i;
const COLOR_MAP = new Map(COLORS.map(([id, , hex]) => [id, hex]));

export const colorHex = (c) => (HEX_RE.test(String(c || "")) ? String(c).toLowerCase() : (COLOR_MAP.get(c) || "#78766e"));
export const colorStyle = (c) => `--etq:${colorHex(c)}`;
export const colorClass = (c) => (COLOR_MAP.has(c) ? `color-${c}` : "");

export function colorPicker(current) {
  let picked = String(current || "oro").toLowerCase();
  const startsCustom = HEX_RE.test(picked);
  const initialHex = colorHex(picked);

  const radios = COLORS.map(([value, labelKey]) => h("input", {
    type: "radio",
    name: "color",
    value: value,
    checked: !startsCustom && value === picked,
    "aria-label": t(labelKey),
  }));

  const customRadio = h("input", {
    type: "radio",
    name: "color",
    value: "__custom__",
    checked: startsCustom,
    "aria-label": t("projects.color.custom_aria"),
  });
  const picker = h("input", {
    type: "color",
    class: "color-picker-nativo",
    value: initialHex,
    "aria-label": t("projects.color.pick_aria"),
  });
  const hexInput = h("input", {
    type: "text",
    class: "color-hex-input",
    value: initialHex,
    maxlength: "7",
    placeholder: "#3b82f6",
    "aria-label": t("projects.color.hex_aria"),
  });
  const customSwatch = h("label", {
    class: `muestra muestra-custom${startsCustom ? " activo" : ""}`,
    style: `--etq:${initialHex}`,
    title: t("projects.color.custom_title"),
  }, customRadio, picker);

  function selectCustom(hex) {
    const clean = hex.toLowerCase();
    picked = clean;
    customRadio.checked = true;
    picker.value = clean;
    hexInput.value = clean;
    customSwatch.style.cssText = `--etq:${clean}`;
    customSwatch.classList.add("activo");
  }

  for (let i = 0; i < radios.length; i++) {
    const [value, , hex] = COLORS[i];
    radios[i].addEventListener("change", () => {
      if (!radios[i].checked) return;
      picked = value;
      picker.value = hex;
      hexInput.value = hex;
      customSwatch.style.cssText = `--etq:${hex}`;
      customSwatch.classList.remove("activo");
    });
  }
  picker.addEventListener("input", () => selectCustom(picker.value));
  hexInput.addEventListener("input", () => {
    const v = hexInput.value.trim();
    const withHash = v.startsWith("#") ? v : `#${v}`;
    if (HEX_RE.test(withHash)) selectCustom(withHash);
  });

  return {
    node: h("div", { class: "selector-color-bloque" },
      h("div", { class: "colores", role: "radiogroup", "aria-label": t("projects.color.group_aria") },
        ...COLORS.map(([value, labelKey, hex], i) => h("label", {
          class: `muestra color-${value}`,
          style: `--etq:${hex}`,
          title: t(labelKey),
        }, radios[i]))),
      h("div", { class: "color-personalizado-fila" },
        customSwatch,
        h("span", { class: "tenue", text: t("projects.color.custom_label") }),
        hexInput)),
    value: () => {
      const v = hexInput.value.trim();
      const withHash = v.startsWith("#") ? v : `#${v}`;
      if (customRadio.checked && HEX_RE.test(withHash)) return withHash.toLowerCase();
      return picked;
    },
  };
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { COLORS as COLORES, colorHex as hexDeColor, colorStyle as estiloColor, colorClass as claseColor };
