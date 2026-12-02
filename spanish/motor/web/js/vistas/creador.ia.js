import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, avisar, insignia } from "../ui.js";
import { anotar } from "../registro.js";
import { cajaAgente, PREFIJO_CREAR } from "./creador-inicio.js";
import { pedidoParaUxyn } from "./anotaciones-texto.js";
import { PEDIDO_COMPLETAR, ayudaSinIA, capacidadesAgente, mensajeAgente, nuevoIdProgreso, trabajando } from "./agente-chat.js";


export async function selectorIA() {
  const sel = h("select", { "aria-label": "Qué IA usar" },
    h("option", { value: "agente|", texto: "uxyn (tu cuenta)" }),
    h("option", { value: "servidor|", texto: "Solo chat con mi clave o suscripción de la web (cuenta)" }));
  try {
    for (const m of await obtener("/api/creador/modelos")) {
      sel.append(h("option", m.suscripcion
        ? { value: `${m.proveedor}|`, "data-suscripcion": "1", texto: `${m.nombre} (tu suscripción, en este equipo${m.riesgo === "bajo" ? "" : " · lee el aviso en Conexiones"})` }
        : { value: `${m.proveedor}|${m.modelo}`, texto: `${m.modelo} (${m.proveedor === "ollama" ? "Ollama" : "LM Studio"}, en este equipo)` }));
    }
  } catch { /* sin modelos locales: solo la cuenta */ }
  try {
    const cuenta = await obtener("/api/cuenta");
    if (cuenta?.tipo !== "sesion" && sel.options.length > 2 && !sel.options[2].dataset.suscripcion) sel.selectedIndex = 2;
  } catch { /* sin datos de cuenta */ }
  const elegido = () => { const [proveedor, modelo] = sel.value.split("|"); return { proveedor, modelo }; };
  return { sel, elegido };
}

export function filtrarPropuestasPendientes(todas) {
  return (todas || []).filter((x) => {
    const estado = String(x.estado || "").toUpperCase();
    if (estado && estado !== "PENDING" && estado !== "PENDIENTE") return false;
    return (x.archivos || []).some((a) => String(a.estado || "").toLowerCase() === "pendiente");
  });
}

export function textoMostrado(texto) {
  const limpio = String(texto || "").trim();
  return limpio.startsWith(PREFIJO_CREAR) ? limpio.slice(PREFIJO_CREAR.length).trim() || limpio : limpio;
}

export function diferenciasLineas(antes, despues) {
  const a = String(antes || "").split("\n");
  const b = String(despues || "").split("\n");
  if (a.length > MAX_LINEAS_LCS || b.length > MAX_LINEAS_LCS) {
    return [...a.map((texto) => ({ tipo: "quitada", texto })), ...b.map((texto) => ({ tipo: "nueva", texto }))];
  }
  const t = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      t[i][j] = a[i] === b[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
    }
  }
  const salida = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { salida.push({ tipo: "igual", texto: a[i] }); i++; j++; }
    else if (t[i + 1][j] >= t[i][j + 1]) salida.push({ tipo: "quitada", texto: a[i++] });
    else salida.push({ tipo: "nueva", texto: b[j++] });
  }
  while (i < a.length) salida.push({ tipo: "quitada", texto: a[i++] });
  while (j < b.length) salida.push({ tipo: "nueva", texto: b[j++] });
  return salida;
}

export function vistaDiferencias(antes, despues) {
  const lineas = diferenciasLineas(antes, despues);
  return h("pre", { class: "diferencias", "aria-label": "Diferencias" },
    lineas.map((l) => h("div", { class: `dif-${l.tipo}`, texto: `${l.tipo === "nueva" ? "+ " : l.tipo === "quitada" ? "− " : "  "}${l.texto}` })));
}

