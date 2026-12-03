// Editor de código ligero, sin dependencias externas (cumple la CSP «default-src 'self'»): un <textarea> real (deshacer,
// pegar, selección, lectores de pantalla y móviles funcionan como siempre) sobre una capa con resaltado de sintaxis y
// números de línea. Lenguajes: Markdown, JSON, Python, YAML y shell. Incluye buscar y reemplazar, marcas de error por
// línea y una vista previa de Markdown que construye nodos (sin HTML inyectado).

import { h, icono } from "./ui.js";
import { crearEditor, divisor, vistaDiferenciasCodigo } from './editor-codigo.editor.js';

const MARCADOR = [/\{\{[^{}\n]*\}\}/y, "t-marcador"];
const CADENA_DOBLE = /"(?:[^"\\\n]|\\.)*"?/y;
const CADENA_SIMPLE = /'(?:[^'\\\n]|\\.)*'?/y;
const NUMERO = [/-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b/y, "t-numero"];
const COMENTARIO_ALMOHADILLA = [/#.*/y, "t-comentario", (linea, i) => i === 0 || /\s/.test(linea[i - 1])];

const REGLAS = {
  json: [
    [/"(?:[^"\\\n]|\\.)*"(?=\s*:)/y, "t-propiedad"], [CADENA_DOBLE, "t-cadena"], NUMERO,
    [/\b(?:true|false|null)\b/y, "t-clave"], MARCADOR,
  ],
  py: [
    [/#.*/y, "t-comentario"], [/[rRbBfFuU]{0,2}(?:"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?)/y, "t-cadena"],
    [/@[\w.]+/y, "t-variable"],
    [/\b(?:def|class|return|if|elif|else|for|while|import|from|as|with|try|except|finally|raise|in|is|not|and|or|None|True|False|lambda|yield|pass|break|continue|global|nonlocal|async|await|assert|del|match|case)\b/y, "t-clave"],
    [/\b(?:self|cls|print|len|range|str|int|dict|list|set|tuple|open|isinstance|super)\b/y, "t-variable"], NUMERO,
  ],
  yaml: [
    COMENTARIO_ALMOHADILLA, [/[\w.-]+(?=\s*:(?:\s|$))/y, "t-propiedad"], [CADENA_DOBLE, "t-cadena"], [CADENA_SIMPLE, "t-cadena"],
    [/\b(?:true|false|null|yes|no|on|off)\b/y, "t-clave"], [/^\s*-(?=\s)/y, "t-lista"], NUMERO, MARCADOR,
  ],
  sh: [
    COMENTARIO_ALMOHADILLA, [CADENA_DOBLE, "t-cadena"], [CADENA_SIMPLE, "t-cadena"], [/\$\{[^}\n]*\}?|\$[\w@*#?$!-]/y, "t-variable"],
    [/\b(?:if|then|else|elif|fi|for|in|do|done|case|esac|while|until|function|return|export|local|readonly|set|unset|exit|echo|cd|source|shift|trap)\b/y, "t-clave"],
    NUMERO,
  ],
  md: [
    [/`[^`\n]+`/y, "t-codigo"], [/\*\*[^*\n]+\*\*|__[^_\n]+__/y, "t-negrita"], [/\[[^\]\n]*\]\([^)\n]*\)/y, "t-enlace"],
    MARCADOR, [/(?<![\w*])\*[^*\s][^*\n]*\*(?!\w)/y, "t-cursiva"],
  ],
};

/** Lenguaje por la extensión del archivo (texto plano si no se conoce). */
export function lenguajeDe(ruta) {
  const ext = String(ruta || "").toLowerCase().split(".").pop();
  return { md: "md", markdown: "md", json: "json", py: "py", yml: "yaml", yaml: "yaml", sh: "sh", bash: "sh" }[ext] || "texto";
}

export const NOMBRE_LENGUAJE = { md: "Markdown", json: "JSON", py: "Python", yaml: "YAML", sh: "Shell", texto: "Texto" };

function trozos(linea, reglas) {
  const salida = [];
  let i = 0;
  let plano = "";
  while (i < linea.length) {
    let hecho = false;
    for (const [re, clase, condicion] of reglas) {
      if (condicion && !condicion(linea, i)) continue;
      re.lastIndex = i;
      const m = re.exec(linea);
      if (m && m[0].length) {
        if (plano) { salida.push(["", plano]); plano = ""; }
        salida.push([clase, m[0]]);
        i += m[0].length;
        hecho = true;
        break;
      }
    }
    if (!hecho) {
      // Avanza hasta el siguiente carácter que pueda empezar algo (rápido en líneas largas sin tokens).
      plano += linea[i];
      i += 1;
    }
  }
  if (plano) salida.push(["", plano]);
  return salida;
}

/** Tokens por línea: [[clase, texto], …] por cada línea. Con estado entre líneas (bloques ``` y cadenas """). */
export function tokenizar(texto, lenguaje) {
  const lineas = String(texto ?? "").split("\n");
  const reglas = REGLAS[lenguaje];
  if (!reglas) return lineas.map((l) => (l ? [["", l]] : []));
  let enBloque = false;
  let triple = "";
  return lineas.map((l) => {
    if (lenguaje === "md") {
      if (/^\s*(```|~~~)/.test(l)) { enBloque = !enBloque; return [["t-codigo", l]]; }
      if (enBloque) return [["t-codigo", l]];
      const titulo = /^#{1,6}\s/.exec(l);
      if (titulo) return [["t-titulo", l]];
      if (/^\s*>/.test(l)) return [["t-cita", l]];
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)) return [["t-comentario", l]];
      const lista = /^\s*(?:[-*+]|\d+[.)])\s/.exec(l);
      if (lista) return [["t-lista", lista[0]], ...trozos(l.slice(lista[0].length), reglas)];
      if (/^\s*\|/.test(l)) return trozos(l, reglas).flatMap(([c, t]) => (c ? [[c, t]] : t.split(/(\|)/).filter(Boolean).map((x) => [x === "|" ? "t-comentario" : "", x])));
      return trozos(l, reglas);
    }
    if (lenguaje === "py") {
      if (triple) {
        const fin = l.indexOf(triple);
        if (fin < 0) return [["t-cadena", l]];
        triple = "";
        return [["t-cadena", l.slice(0, fin + 3)], ...trozos(l.slice(fin + 3), reglas)];
      }
      const m = /("""|''')/.exec(l);
      if (m && !l.slice(0, m.index).includes("#")) {
        const resto = l.slice(m.index + 3);
        if (!resto.includes(m[1])) {
          triple = m[1];
          return [...trozos(l.slice(0, m.index), reglas), ["t-cadena", l.slice(m.index)]];
        }
      }
    }
    return trozos(l, reglas);
  });
}

/** Nodos con el resaltado (spans), listos para la capa bajo el textarea. */
export function resaltar(texto, lenguaje) {
  const frag = document.createDocumentFragment();
  tokenizar(texto, lenguaje).forEach((linea, n) => {
    if (n) frag.append("\n");
    for (const [clase, t] of linea) frag.append(clase ? h("span", { class: clase, texto: t }) : t);
  });
  frag.append("\n");   // el último salto evita que la capa se quede una línea corta al final
  return frag;
}

// Vista previa de Markdown ---------------------------------------------------------------------------------------

function enLinea(texto) {
  const salida = [];
  const re = /(`[^`]+`)|(\*\*[^*]+\*\*|__[^_]+__)|(\*[^*\s][^*]*\*|_[^_\s][^_]*_)|(\[[^\]]*\]\([^)\s]*\))|(\{\{[^{}]*\}\})/g;
  let ultimo = 0;
  for (let m = re.exec(texto); m; m = re.exec(texto)) {
    if (m.index > ultimo) salida.push(texto.slice(ultimo, m.index));
    const t = m[0];
    if (m[1]) salida.push(h("code", { texto: t.slice(1, -1) }));
    else if (m[2]) salida.push(h("strong", {}, enLinea(t.slice(2, -2))));
    else if (m[3]) salida.push(h("em", {}, enLinea(t.slice(1, -1))));
    else if (m[4]) {
      const [, etiqueta, url] = /^\[([^\]]*)\]\(([^)\s]*)\)$/.exec(t);
      salida.push(/^https?:\/\//i.test(url)
        ? h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, enLinea(etiqueta))
        : h("span", { class: "enlace-local", title: url }, enLinea(etiqueta)));
    } else salida.push(h("mark", { class: "marcador", texto: t }));
    ultimo = m.index + t.length;
  }
  if (ultimo < texto.length) salida.push(texto.slice(ultimo));
  return salida;
}

/** Markdown → nodos DOM (subconjunto: títulos, párrafos, listas, citas, código, tablas, separadores). */
export function markdownANodos(texto) {
  // Los comentarios HTML (como los marcadores de entrada de uxyngraphar) no se ven en la vista previa.
  const lineas = String(texto ?? "").replace(/\r/g, "").replace(/<!--[\s\S]*?-->/g, "").split("\n");
  const raiz = h("div", { class: "vista-md" });
  let i = 0;
  while (i < lineas.length) {
    const l = lineas[i];
    if (!l.trim()) { i++; continue; }
    const valla = /^\s*(```|~~~)(.*)$/.exec(l);
    if (valla) {
      const cuerpo = [];
      for (i++; i < lineas.length && !lineas[i].trim().startsWith(valla[1]); i++) cuerpo.push(lineas[i]);
      i++;
      raiz.append(h("pre", {}, h("code", { texto: cuerpo.join("\n") })));
      continue;
    }
    const titulo = /^(#{1,6})\s+(.*)$/.exec(l);
    if (titulo) { raiz.append(h(`h${titulo[1].length}`, {}, enLinea(titulo[2]))); i++; continue; }
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)) { raiz.append(h("hr", {})); i++; continue; }
    if (/^\s*>/.test(l)) {
      const cita = [];
      for (; i < lineas.length && /^\s*>/.test(lineas[i]); i++) cita.push(lineas[i].replace(/^\s*>\s?/, ""));
      raiz.append(h("blockquote", {}, markdownANodos(cita.join("\n")).childNodes.length ? [...markdownANodos(cita.join("\n")).childNodes] : null));
      continue;
    }
    if (/^\s*\|/.test(l)) {
      const filas = [];
      for (; i < lineas.length && /^\s*\|/.test(lineas[i]); i++) filas.push(lineas[i]);
      const celdas = (f) => f.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const separador = filas.length > 1 && /^[\s|:-]+$/.test(filas[1]);
      const cabeza = separador ? celdas(filas[0]) : null;
      const cuerpo = (separador ? filas.slice(2) : filas).map(celdas);
      raiz.append(h("table", {},
        cabeza ? h("thead", {}, h("tr", {}, cabeza.map((c) => h("th", {}, enLinea(c))))) : null,
        h("tbody", {}, cuerpo.map((f) => h("tr", {}, f.map((c) => h("td", {}, enLinea(c))))))));
      continue;
    }
    const item = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(l);
    if (item) {
      const ordenada = /\d/.test(item[2]);
      const lista = h(ordenada ? "ol" : "ul", {});
      for (; i < lineas.length; i++) {
        const m = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(lineas[i]);
        if (!m) {
          if (lineas[i].trim() && /^\s{2,}/.test(lineas[i]) && lista.lastChild) { lista.lastChild.append(" ", ...enLinea(lineas[i].trim())); continue; }
          break;
        }
        const tarea = /^\[([ xX])\]\s+(.*)$/.exec(m[3]);
        lista.append(h("li", { class: m[1].length >= 2 ? "anidado" : null },
          tarea ? h("input", { type: "checkbox", checked: tarea[1] !== " ", disabled: true }) : null,
          tarea ? " " : null, enLinea(tarea ? tarea[2] : m[3])));
      }
      raiz.append(lista);
      continue;
    }
    const parrafo = [];
    for (; i < lineas.length && lineas[i].trim() && !/^(#{1,6}\s|\s*(```|~~~)|\s*>|\s*\||\s*([-*+]|\d+[.)])\s)/.test(lineas[i]); i++) parrafo.push(lineas[i].trim());
    if (!parrafo.length) { parrafo.push(l.trim()); i++; }
    raiz.append(h("p", {}, enLinea(parrafo.join(" "))));
  }
  return raiz;
}

// Editor ------------------------------------------------------------------------------------------------------------

/**
 * Crea el editor. Devuelve { nodo, area, fijar(texto, lenguaje), valor(), irALinea(n), marcar(lineas), buscar(),
 * enfocar(), estado() }. `alCambiar` se llama en cada cambio; `alGuardar` con Ctrl+S; `alCursor` al moverse.
 */

/** Vista de diferencias en dos columnas de números (antes | después), de solo lectura. */

/** Divisor arrastrable: cambia la variable CSS `variable` de `contenedor` (en px) y la recuerda en localStorage. */

export { crearEditor, vistaDiferenciasCodigo, divisor };
