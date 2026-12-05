// Lightweight code editor, no external dependencies (meets the "default-src 'self'" CSP): a real
// <textarea> (undo, paste, selection, screen readers and mobiles work as always) over a layer with syntax
// highlighting and line numbers. Languages: Markdown, JSON, Python, YAML and shell. Includes find and
// replace, per-line error marks and a Markdown preview that builds nodes (no injected HTML).

import { h } from "./ui.js";

const MARKER = [/\{\{[^{}\n]*\}\}/y, "t-marcador"];
const DQUOTE = /"(?:[^"\\\n]|\\.)*"?/y;
const SQUOTE = /'(?:[^'\\\n]|\\.)*'?/y;
const NUMBER = [/-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b/y, "t-numero"];
const HASH_COMMENT = [/#.*/y, "t-comentario", (linea, i) => i === 0 || /\s/.test(linea[i - 1])];

// Token class names are the CSS vocabulary (`t-<name>`); they stay until the final class-map phase.
const RULES = {
  json: [
    [/"(?:[^"\\\n]|\\.)*"(?=\s*:)/y, "t-propiedad"], [DQUOTE, "t-cadena"], NUMBER,
    [/\b(?:true|false|null)\b/y, "t-clave"], MARKER,
  ],
  py: [
    [/#.*/y, "t-comentario"], [/[rRbBfFuU]{0,2}(?:"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?)/y, "t-cadena"],
    [/@[\w.]+/y, "t-variable"],
    [/\b(?:def|class|return|if|elif|else|for|while|import|from|as|with|try|except|finally|raise|in|is|not|and|or|None|True|False|lambda|yield|pass|break|continue|global|nonlocal|async|await|assert|del|match|case)\b/y, "t-clave"],
    [/\b(?:self|cls|print|len|range|str|int|dict|list|set|tuple|open|isinstance|super)\b/y, "t-variable"], NUMBER,
  ],
  yaml: [
    HASH_COMMENT, [/[\w.-]+(?=\s*:(?:\s|$))/y, "t-propiedad"], [DQUOTE, "t-cadena"], [SQUOTE, "t-cadena"],
    [/\b(?:true|false|null|yes|no|on|off)\b/y, "t-clave"], [/^\s*-(?=\s)/y, "t-lista"], NUMBER, MARKER,
  ],
  sh: [
    HASH_COMMENT, [DQUOTE, "t-cadena"], [SQUOTE, "t-cadena"], [/\$\{[^}\n]*\}?|\$[\w@*#?$!-]/y, "t-variable"],
    [/\b(?:if|then|else|elif|fi|for|in|do|done|case|esac|while|until|function|return|export|local|readonly|set|unset|exit|echo|cd|source|shift|trap)\b/y, "t-clave"],
    NUMBER,
  ],
  md: [
    [/`[^`\n]+`/y, "t-codigo"], [/\*\*[^*\n]+\*\*|__[^_\n]+__/y, "t-negrita"], [/\[[^\]\n]*\]\([^)\n]*\)/y, "t-enlace"],
    MARKER, [/(?<![\w*])\*[^*\s][^*\n]*\*(?!\w)/y, "t-cursiva"],
  ],
};

/** Language from the file extension (plain text when unknown). */
export function languageOf(ruta) {
  const ext = String(ruta || "").toLowerCase().split(".").pop();
  return { md: "md", markdown: "md", json: "json", py: "py", yml: "yaml", yaml: "yaml", sh: "sh", bash: "sh" }[ext] || "texto";
}

// Language names are proper nouns, the same in every locale.
export const LANGUAGE_NAMES = { md: "Markdown", json: "JSON", py: "Python", yaml: "YAML", sh: "Shell", texto: "Texto" };

function chunks(linea, rules) {
  const out = [];
  let i = 0;
  let plain = "";
  while (i < linea.length) {
    let matched = false;
    for (const [re, cls, condition] of rules) {
      if (condition && !condition(linea, i)) continue;
      re.lastIndex = i;
      const m = re.exec(linea);
      if (m && m[0].length) {
        if (plain) { out.push(["", plain]); plain = ""; }
        out.push([cls, m[0]]);
        i += m[0].length;
        matched = true;
        break;
      }
    }
    if (!matched) {
      // Advances to the next character that could start something (fast on long token-less lines).
      plain += linea[i];
      i += 1;
    }
  }
  if (plain) out.push(["", plain]);
  return out;
}

/** Tokens per line: [[cls, text], ...] per line. With state across lines (``` blocks and """ strings). */
export function tokenize(texto, lenguaje) {
  const lineas = String(texto ?? "").split("\n");
  const rules = RULES[lenguaje];
  if (!rules) return lineas.map((l) => (l ? [["", l]] : []));
  let inBlock = false;
  let triple = "";
  return lineas.map((l) => {
    if (lenguaje === "md") {
      if (/^\s*(```|~~~)/.test(l)) { inBlock = !inBlock; return [["t-codigo", l]]; }
      if (inBlock) return [["t-codigo", l]];
      const heading = /^#{1,6}\s/.exec(l);
      if (heading) return [["t-titulo", l]];
      if (/^\s*>/.test(l)) return [["t-cita", l]];
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)) return [["t-comentario", l]];
      const list = /^\s*(?:[-*+]|\d+[.)])\s/.exec(l);
      if (list) return [["t-lista", list[0]], ...chunks(l.slice(list[0].length), rules)];
      if (/^\s*\|/.test(l)) return chunks(l, rules).flatMap(([c, t]) => (c ? [[c, t]] : t.split(/(\|)/).filter(Boolean).map((x) => [x === "|" ? "t-comentario" : "", x])));
      return chunks(l, rules);
    }
    if (lenguaje === "py") {
      if (triple) {
        const end = l.indexOf(triple);
        if (end < 0) return [["t-cadena", l]];
        triple = "";
        return [["t-cadena", l.slice(0, end + 3)], ...chunks(l.slice(end + 3), rules)];
      }
      const m = /("""|''')/.exec(l);
      if (m && !l.slice(0, m.index).includes("#")) {
        const rest = l.slice(m.index + 3);
        if (!rest.includes(m[1])) {
          triple = m[1];
          return [...chunks(l.slice(0, m.index), rules), ["t-cadena", l.slice(m.index)]];
        }
      }
    }
    return chunks(l, rules);
  });
}

/** Nodes with the highlighting (spans), ready for the layer under the textarea. */
export function highlight(texto, lenguaje) {
  const frag = document.createDocumentFragment();
  tokenize(texto, lenguaje).forEach((linea, n) => {
    if (n) frag.append("\n");
    for (const [cls, t] of linea) frag.append(cls ? h("span", { class: cls, text: t }) : t);
  });
  frag.append("\n");   // the trailing break keeps the layer from ending one line short
  return frag;
}

// Markdown preview ------------------------------------------------------------------------------------------------

function inline(texto) {
  const out = [];
  const re = /(`[^`]+`)|(\*\*[^*]+\*\*|__[^_]+__)|(\*[^*\s][^*]*\*|_[^_\s][^_]*_)|(\[[^\]]*\]\([^)\s]*\))|(\{\{[^{}]*\}\})/g;
  let last = 0;
  for (let m = re.exec(texto); m; m = re.exec(texto)) {
    if (m.index > last) out.push(texto.slice(last, m.index));
    const t = m[0];
    if (m[1]) out.push(h("code", { text: t.slice(1, -1) }));
    else if (m[2]) out.push(h("strong", {}, inline(t.slice(2, -2))));
    else if (m[3]) out.push(h("em", {}, inline(t.slice(1, -1))));
    else if (m[4]) {
      const [, label, url] = /^\[([^\]]*)\]\(([^)\s]*)\)$/.exec(t);
      out.push(/^https?:\/\//i.test(url)
        ? h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, inline(label))
        : h("span", { class: "enlace-local", title: url }, inline(label)));
    } else out.push(h("mark", { class: "marcador", text: t }));
    last = m.index + t.length;
  }
  if (last < texto.length) out.push(texto.slice(last));
  return out;
}

/** Markdown -> DOM nodes (subset: headings, paragraphs, lists, quotes, code, tables, separators). */
export function markdownANodos(texto) {
  // HTML comments (like the uxyngraphar entry markers) are not shown in the preview.
  const lineas = String(texto ?? "").replace(/\r/g, "").replace(/<!--[\s\S]*?-->/g, "").split("\n");
  const root = h("div", { class: "vista-md" });
  let i = 0;
  while (i < lineas.length) {
    const l = lineas[i];
    if (!l.trim()) { i++; continue; }
    const fence = /^\s*(```|~~~)(.*)$/.exec(l);
    if (fence) {
      const body = [];
      for (i++; i < lineas.length && !lineas[i].trim().startsWith(fence[1]); i++) body.push(lineas[i]);
      i++;
      root.append(h("pre", {}, h("code", { text: body.join("\n") })));
      continue;
    }
    const heading = /^(#{1,6})\s+(.*)$/.exec(l);
    if (heading) { root.append(h(`h${heading[1].length}`, {}, inline(heading[2]))); i++; continue; }
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)) { root.append(h("hr", {})); i++; continue; }
    if (/^\s*>/.test(l)) {
      const quote = [];
      for (; i < lineas.length && /^\s*>/.test(lineas[i]); i++) quote.push(lineas[i].replace(/^\s*>\s?/, ""));
      root.append(h("blockquote", {}, markdownANodos(quote.join("\n")).childNodes.length ? [...markdownANodos(quote.join("\n")).childNodes] : null));
      continue;
    }
    if (/^\s*\|/.test(l)) {
      const rows = [];
      for (; i < lineas.length && /^\s*\|/.test(lineas[i]); i++) rows.push(lineas[i]);
      const cells = (f) => f.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const separator = rows.length > 1 && /^[\s|:-]+$/.test(rows[1]);
      const head = separator ? cells(rows[0]) : null;
      const body = (separator ? rows.slice(2) : rows).map(cells);
      root.append(h("table", {},
        head ? h("thead", {}, h("tr", {}, head.map((c) => h("th", {}, inline(c))))) : null,
        h("tbody", {}, body.map((f) => h("tr", {}, f.map((c) => h("td", {}, inline(c))))))));
      continue;
    }
    const item = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(l);
    if (item) {
      const ordered = /\d/.test(item[2]);
      const list = h(ordered ? "ol" : "ul", {});
      for (; i < lineas.length; i++) {
        const m = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(lineas[i]);
        if (!m) {
          if (lineas[i].trim() && /^\s{2,}/.test(lineas[i]) && list.lastChild) { list.lastChild.append(" ", ...inline(lineas[i].trim())); continue; }
          break;
        }
        const task = /^\[([ xX])\]\s+(.*)$/.exec(m[3]);
        list.append(h("li", { class: m[1].length >= 2 ? "anidado" : null },
          task ? h("input", { type: "checkbox", checked: task[1] !== " ", disabled: true }) : null,
          task ? " " : null, inline(task ? task[2] : m[3])));
      }
      root.append(list);
      continue;
    }
    const paragraph = [];
    for (; i < lineas.length && lineas[i].trim() && !/^(#{1,6}\s|\s*(```|~~~)|\s*>|\s*\||\s*([-*+]|\d+[.)])\s)/.test(lineas[i]); i++) paragraph.push(lineas[i].trim());
    if (!paragraph.length) { paragraph.push(l.trim()); i++; }
    root.append(h("p", {}, inline(paragraph.join(" "))));
  }
  return root;
}

// Editor -----------------------------------------------------------------------------------------------------------

/**
 * Creates the editor. Returns { nodo, area, fijar(texto, lenguaje), valor(), irALinea(n), marcar(lineas), buscar(),
 * enfocar(), estado() }. `alCambiar` runs on every change; `alGuardar` on Ctrl+S; `alCursor` on movement.
 */

/** Two-column line-number diff view (before | after), read-only. */

/** Draggable splitter: changes the CSS variable `variable` of `contenedor` (in px) and remembers it in localStorage. */

import { createEditor, codeDiffView, splitter } from "./code-editor.editor.js";
export { createEditor, codeDiffView, splitter };

// Spanish aliases (1.x compatibility): still imported by unmigrated views and node tests.
export {
  languageOf as lenguajeDe, LANGUAGE_NAMES as NOMBRE_LENGUAJE, tokenize as tokenizar, highlight as resaltar,
  createEditor as crearEditor, codeDiffView as vistaDiferenciasCodigo, splitter as divisor,
};

