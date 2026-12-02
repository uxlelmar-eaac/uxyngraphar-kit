// Paleta de colores para carpetas de proyectos.

import { h } from "../ui.js";

export const COLORES = [
  ["oro", "Oro", "#c9a800"],
  ["ambar", "Ámbar", "#f59e0b"],
  ["naranja", "Naranja", "#ea580c"],
  ["coral", "Coral", "#fb7185"],
  ["rojo", "Rojo", "#dc2626"],
  ["rosa", "Rosa", "#ec4899"],
  ["magenta", "Magenta", "#d946ef"],
  ["morado", "Morado", "#9333ea"],
  ["violeta", "Violeta", "#6366f1"],
  ["azul", "Azul", "#3b82f6"],
  ["celeste", "Celeste", "#0ea5e9"],
  ["cian", "Cian", "#06b6d4"],
  ["turquesa", "Turquesa", "#14b8a6"],
  ["verde", "Verde", "#10b981"],
  ["lima", "Lima", "#84cc16"],
  ["oliva", "Oliva", "#a3a322"],
  ["arena", "Arena", "#b8aa83"],
  ["gris", "Gris", "#78766e"],
];

const HEX_RE = /^#[0-9a-f]{6}$/i;
const MAPA_COLORES = new Map(COLORES.map(([id, , hex]) => [id, hex]));

export const hexDeColor = (c) => (HEX_RE.test(String(c || "")) ? String(c).toLowerCase() : (MAPA_COLORES.get(c) || "#78766e"));
export const estiloColor = (c) => `--etq:${hexDeColor(c)}`;
export const claseColor = (c) => (MAPA_COLORES.has(c) ? `color-${c}` : "");

export function selectorColor(actual) {
  let elegido = String(actual || "oro").toLowerCase();
  const esPersonalizadoInicial = HEX_RE.test(elegido);
  const hexInicial = hexDeColor(elegido);

  const radios = COLORES.map(([valor, texto]) => h("input", {
    type: "radio",
    name: "color",
    value: valor,
    checked: !esPersonalizadoInicial && valor === elegido,
    "aria-label": texto,
  }));

  const radioCustom = h("input", {
    type: "radio",
    name: "color",
    value: "__custom__",
    checked: esPersonalizadoInicial,
    "aria-label": "Color personalizado",
  });
  const picker = h("input", {
    type: "color",
    class: "color-picker-nativo",
    value: hexInicial,
    "aria-label": "Elegir color personalizado",
  });
  const hexInput = h("input", {
    type: "text",
    class: "color-hex-input",
    value: hexInicial,
    maxlength: "7",
    placeholder: "#3b82f6",
    "aria-label": "Código hexadecimal",
  });
  const muestraCustom = h("label", {
    class: `muestra muestra-custom${esPersonalizadoInicial ? " activo" : ""}`,
    style: `--etq:${hexInicial}`,
    title: "Color personalizado",
  }, radioCustom, picker);

  function seleccionarCustom(hex) {
    const limpio = hex.toLowerCase();
    elegido = limpio;
    radioCustom.checked = true;
    picker.value = limpio;
    hexInput.value = limpio;
    muestraCustom.style.cssText = `--etq:${limpio}`;
    muestraCustom.classList.add("activo");
  }

  for (let i = 0; i < radios.length; i++) {
    const [valor, , hex] = COLORES[i];
    radios[i].addEventListener("change", () => {
      if (!radios[i].checked) return;
      elegido = valor;
      picker.value = hex;
      hexInput.value = hex;
      muestraCustom.style.cssText = `--etq:${hex}`;
      muestraCustom.classList.remove("activo");
    });
  }
  picker.addEventListener("input", () => seleccionarCustom(picker.value));
  hexInput.addEventListener("input", () => {
    const v = hexInput.value.trim();
    const conNumeral = v.startsWith("#") ? v : `#${v}`;
    if (HEX_RE.test(conNumeral)) seleccionarCustom(conNumeral);
  });

  return {
    nodo: h("div", { class: "selector-color-bloque" },
      h("div", { class: "colores", role: "radiogroup", "aria-label": "Color" },
        ...COLORES.map(([valor, texto, hex], i) => h("label", {
          class: `muestra color-${valor}`,
          style: `--etq:${hex}`,
          title: texto,
        }, radios[i]))),
      h("div", { class: "color-personalizado-fila" },
        muestraCustom,
        h("span", { class: "tenue", texto: "Personalizado:" }),
        hexInput)),
    valor: () => {
      const v = hexInput.value.trim();
      const conNumeral = v.startsWith("#") ? v : `#${v}`;
      if (radioCustom.checked && HEX_RE.test(conNumeral)) return conNumeral.toLowerCase();
      return elegido;
    },
  };
}