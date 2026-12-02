import { resaltar } from "./editor-codigo.js";
import { h, icono } from "./ui.js";


export function crearEditor({ alCambiar = () => {}, alGuardar = () => {}, alCursor = () => {}, etiqueta = "Contenido del archivo" } = {}) {
  const area = h("textarea", {
    class: "ec-texto", spellcheck: "false", autocapitalize: "off", autocomplete: "off",
    "aria-label": etiqueta, wrap: "soft", rows: "1", cols: "1",
  });
  area.style.whiteSpace = "pre-wrap";
  area.style.overflowWrap = "anywhere";
  area.style.wordBreak = "break-word";
  const capa = h("pre", { class: "ec-capa", "aria-hidden": "true" });
  const numeros = h("div", { class: "ec-numeros", "aria-hidden": "true" });
  const zonaTexto = h("div", { class: "ec-zona" }, capa, area);
  let lenguaje = "texto";
  let marcas = new Map();
  let pendiente = 0;
  let lineasPintadas = -1;
  let escapado = false;
  let medidor = null;

  function anchoTexto() {
    const cs = getComputedStyle(area);
    return Math.max(40, area.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0));
  }
  function asegurarMedidor() {
    if (medidor?.isConnected) return medidor;
    medidor = document.createElement("div");
    medidor.className = "ec-medidor";
    medidor.setAttribute("aria-hidden", "true");
    document.body.append(medidor);
    return medidor;
  }
  function altosDeLinea(lineas) {
    const cs = getComputedStyle(area);
    const m = asegurarMedidor();
    m.style.font = cs.font;
    m.style.lineHeight = cs.lineHeight;
    m.style.letterSpacing = cs.letterSpacing;
    m.style.tabSize = cs.tabSize;
    m.style.width = `${anchoTexto()}px`;
    const base = parseFloat(cs.lineHeight) || 20;
    return lineas.map((l) => {
      m.textContent = l.length ? l : " ";
      return Math.max(base, m.offsetHeight || base);
    });
  }
  function pintarNumeros() {
    const lineas = area.value.split("\n");
    const n = lineas.length;
    const altos = altosDeLinea(lineas);
    lineasPintadas = n;
    const frag = document.createDocumentFragment();
    for (let i = 1; i <= n; i++) {
      const msg = marcas.get(i);
      const nodo = h("div", msg ? { class: "error", title: msg } : {}, String(i));
      nodo.style.height = `${altos[i - 1]}px`;
      frag.append(nodo);
    }
    numeros.replaceChildren(frag);
  }
  function pintar() {
    pendiente = 0;
    capa.replaceChildren(resaltar(area.value, lenguaje));
    pintarNumeros();
    // Dos frames: el scrollbar ya cambió el ancho útil y hay que realinear envolturas.
    sincronizar();
    requestAnimationFrame(() => {
      pintarNumeros();
      sincronizar();
    });
  }
  const programar = () => { if (!pendiente) pendiente = requestAnimationFrame(pintar); };
  function sincronizar() {
    const top = area.scrollTop;
    capa.scrollTop = top;
    numeros.scrollTop = top;
    capa.scrollLeft = 0;
    area.scrollLeft = 0;
  }
  function posicion() {
    const antes = area.value.slice(0, area.selectionStart);
    const linea = antes.split("\n").length;
    return { linea, columna: area.selectionStart - antes.lastIndexOf("\n"), lineas: area.value.split("\n").length };
  }
  area.addEventListener("input", () => { programar(); alCambiar(area.value); alCursor(posicion()); });
  area.addEventListener("scroll", sincronizar);
  for (const ev of ["keyup", "click", "select"]) area.addEventListener(ev, () => alCursor(posicion()));
  area.addEventListener("keydown", (e) => {
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); alGuardar(); return; }
    if (mod && (e.key.toLowerCase() === "f" || e.key.toLowerCase() === "h")) { e.preventDefault(); abrirBuscar(e.key.toLowerCase() === "h"); return; }
    if (e.key === "Escape") { escapado = true; cerrarBuscar(); return; }
    if (e.key === "Tab" && !escapado && !e.altKey && !mod) {
      // Tab sangra (dos espacios); Esc y luego Tab sale del editor (accesible con teclado).
      e.preventDefault();
      const { selectionStart: a, selectionEnd: b, value: v } = area;
      const inicio = v.lastIndexOf("\n", a - 1) + 1;
      if (a !== b && v.slice(a, b).includes("\n") || e.shiftKey) {
        const fin = b;
        const bloque = v.slice(inicio, fin);
        const nuevo = e.shiftKey ? bloque.replace(/^ {1,2}/gm, "") : bloque.replace(/^/gm, "  ");
        area.setRangeText(nuevo, inicio, fin, "select");
      } else {
        area.setRangeText("  ", a, b, "end");
      }
      area.dispatchEvent(new Event("input"));
      return;
    }
    escapado = false;
    if (e.key === "Enter" && !mod && !e.shiftKey && !e.altKey) {
      // Mantiene la sangría (y la viñeta de las listas de Markdown).
      const { selectionStart: a, value: v } = area;
      const linea = v.slice(v.lastIndexOf("\n", a - 1) + 1, a);
      const sangria = /^\s*/.exec(linea)[0];
      const vineta = lenguaje === "md" ? /^\s*([-*+]\s(?:\[[ xX]\]\s)?)/.exec(linea) : null;
      if (vineta && linea.trim() === vineta[1].trim()) return;   // viñeta vacía: Enter normal (termina la lista)
      if (sangria || vineta) {
        e.preventDefault();
        area.setRangeText(`\n${sangria}${vineta ? vineta[1].replace(/\[[xX]\]/, "[ ]").trimStart() : ""}`, a, area.selectionEnd, "end");
        area.dispatchEvent(new Event("input"));
      }
    }
  });

  // Buscar y reemplazar ------------------------------------------------------------------------------------------
  const qBuscar = h("input", { type: "search", placeholder: "Buscar", "aria-label": "Buscar en el archivo" });
  const qReemplazar = h("input", { type: "text", placeholder: "Reemplazar por", "aria-label": "Reemplazar por" });
  const mayus = h("input", { type: "checkbox", "aria-label": "Distinguir mayúsculas" });
  const contador = h("span", { class: "tenue ec-contador", "aria-live": "polite" });
  const filaReemplazar = h("div", { class: "fila ec-fila-reemplazar", hidden: true });
  const mini = (texto, accion, titulo) => {
    const b = h("button", { type: "button", class: "boton pequeno fantasma", title: titulo || texto, texto });
    b.addEventListener("click", accion);
    return b;
  };
  const barra = h("div", { class: "ec-buscar", hidden: true, role: "search" },
    h("div", { class: "fila" }, qBuscar, h("label", { class: "fila tenue", title: "Distinguir mayúsculas" }, mayus, "Aa"), contador,
      mini("↑", () => saltar(-1), "Anterior (Mayús+Enter)"), mini("↓", () => saltar(1), "Siguiente (Enter)"),
      mini("Reemplazar…", () => { filaReemplazar.hidden = !filaReemplazar.hidden; if (!filaReemplazar.hidden) qReemplazar.focus(); }),
      mini("×", () => { cerrarBuscar(); area.focus(); }, "Cerrar (Esc)")),
    filaReemplazar);
  filaReemplazar.append(qReemplazar, mini("Reemplazar", () => reemplazar(false)), mini("Reemplazar todo", () => reemplazar(true)));
  const normal = (t) => (mayus.checked ? t : t.toLowerCase());
  function coincidencias() {
    const q = qBuscar.value;
    if (!q) return [];
    const texto = normal(area.value);
    const aguja = normal(q);
    const salida = [];
    for (let i = texto.indexOf(aguja); i >= 0; i = texto.indexOf(aguja, i + Math.max(1, aguja.length))) salida.push(i);
    return salida;
  }
  function contar(actual = -1) {
    const n = coincidencias().length;
    contador.textContent = qBuscar.value ? (n ? `${actual >= 0 ? `${actual + 1} de ` : ""}${n}` : "sin resultados") : "";
  }
  function seleccionar(inicio, fin) {
    area.focus({ preventScroll: true });
    area.setSelectionRange(inicio, fin);
    const linea = area.value.slice(0, inicio).split("\n").length;
    const fila = numeros.children[linea - 1];
    if (fila) {
      const tope = fila.offsetTop;
      area.scrollTop = Math.max(0, tope - area.clientHeight / 2);
    }
    sincronizar();
  }
  function saltar(dir) {
    const lista = coincidencias();
    if (!lista.length) return contar();
    const desde = dir > 0 ? area.selectionEnd : area.selectionStart - 1;
    let k = dir > 0 ? lista.findIndex((i) => i >= desde) : lista.findLastIndex((i) => i <= desde - 0);
    if (k < 0) k = dir > 0 ? 0 : lista.length - 1;
    seleccionar(lista[k], lista[k] + qBuscar.value.length);
    contar(k);
    qBuscar.focus();
  }
  function reemplazar(todo) {
    const q = qBuscar.value;
    if (!q) return;
    if (todo) {
      const lista = coincidencias();
      if (!lista.length) return contar();
      for (const i of [...lista].reverse()) area.setRangeText(qReemplazar.value, i, i + q.length, "preserve");
      area.dispatchEvent(new Event("input"));
      contador.textContent = `${lista.length} reemplazado(s)`;
      return;
    }
    const sel = area.value.slice(area.selectionStart, area.selectionEnd);
    if (normal(sel) === normal(q)) {
      area.setRangeText(qReemplazar.value, area.selectionStart, area.selectionEnd, "end");
      area.dispatchEvent(new Event("input"));
    }
    saltar(1);
  }
  qBuscar.addEventListener("input", () => contar());
  mayus.addEventListener("change", () => contar());
  qBuscar.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); saltar(e.shiftKey ? -1 : 1); }
    if (e.key === "Escape") { e.preventDefault(); cerrarBuscar(); area.focus(); }
  });
  qReemplazar.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); reemplazar(false); }
    if (e.key === "Escape") { e.preventDefault(); cerrarBuscar(); area.focus(); }
  });
  function abrirBuscar(conReemplazo = false) {
    barra.hidden = false;
    filaReemplazar.hidden = !conReemplazo && filaReemplazar.hidden;
    const sel = area.value.slice(area.selectionStart, area.selectionEnd);
    if (sel && !sel.includes("\n")) qBuscar.value = sel;
    qBuscar.focus();
    qBuscar.select();
    contar();
  }
  function cerrarBuscar() { barra.hidden = true; }

  const nodo = h("div", { class: "ec" }, barra, h("div", { class: "ec-cuerpo" }, numeros, zonaTexto));
  let anchoVisto = 0;
  const ro = typeof ResizeObserver === "function"
    ? new ResizeObserver(() => {
      const w = area.clientWidth;
      if (Math.abs(w - anchoVisto) < 2) return;
      anchoVisto = w;
      lineasPintadas = -1;
      programar();
    })
    : null;
  ro?.observe(zonaTexto);

  return {
    nodo,
    area,
    fijar(texto, lang = lenguaje) {
      lenguaje = lang;
      nodo.dataset.lenguaje = lang;
      area.value = texto ?? "";
      area.scrollTop = 0;
      area.scrollLeft = 0;
      lineasPintadas = -1;
      pintar();
    },
    repintar: pintar,
    valor: () => area.value,
    lenguaje: () => lenguaje,
    irALinea(n, columna = 1) {
      const lineas = area.value.split("\n");
      const k = Math.min(Math.max(1, n), lineas.length);
      const inicio = lineas.slice(0, k - 1).reduce((s, l) => s + l.length + 1, 0) + Math.max(0, columna - 1);
      seleccionar(inicio, inicio + Math.max(0, (lineas[k - 1] || "").length - Math.max(0, columna - 1)));
    },
    marcar(mapa) { marcas = new Map(Object.entries(mapa || {}).map(([k, v]) => [Number(k), v])); lineasPintadas = -1; pintarNumeros(); },
    buscar: abrirBuscar,
    enfocar: () => area.focus(),
    estado: () => ({ seleccion: [area.selectionStart, area.selectionEnd], scroll: [area.scrollTop, area.scrollLeft] }),
    restaurar(e) {
      if (!e) return;
      area.setSelectionRange(...e.seleccion);
      [area.scrollTop, area.scrollLeft] = e.scroll;
      sincronizar();
    },
    posicion,
  };
}

export function vistaDiferenciasCodigo(lineas) {
  let a = 0;
  let b = 0;
  return h("div", { class: "ec-diff", role: "table", "aria-label": "Diferencias" },
    lineas.map((l) => {
      if (l.tipo !== "nueva") a++;
      if (l.tipo !== "quitada") b++;
      return h("div", { class: `ec-diff-fila dif-${l.tipo}`, role: "row" },
        h("span", { class: "ec-diff-n", texto: l.tipo === "nueva" ? "" : String(a) }),
        h("span", { class: "ec-diff-n", texto: l.tipo === "quitada" ? "" : String(b) }),
        h("span", { class: "ec-diff-signo", texto: l.tipo === "nueva" ? "+" : l.tipo === "quitada" ? "−" : " " }),
        h("span", { class: "ec-diff-texto", texto: l.texto || " " }));
    }));
}

export function divisor(contenedor, variable, clave, { minimo = 140, maximo = 640, inicial = 240, invertir = false } = {}) {
  const asa = h("div", { class: "ec-divisor", role: "separator", tabindex: "0", "aria-orientation": "vertical", title: "Arrastra para cambiar el ancho" }, icono("asa"));
  let ancho = inicial;
  try { ancho = Number(localStorage.getItem(clave)) || inicial; } catch { /* */ }
  const aplicar = (px) => {
    ancho = Math.round(Math.min(maximo, Math.max(minimo, px)));
    contenedor.style.setProperty(variable, `${ancho}px`);
    asa.setAttribute("aria-valuenow", String(ancho));
    try { localStorage.setItem(clave, String(ancho)); } catch { /* */ }
  };
  aplicar(ancho);
  asa.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    asa.setPointerCapture(e.pointerId);
    const x0 = e.clientX;
    const a0 = ancho;
    const mover = (ev) => aplicar(a0 + (invertir ? x0 - ev.clientX : ev.clientX - x0));
    const soltar = () => { asa.removeEventListener("pointermove", mover); asa.removeEventListener("pointerup", soltar); };
    asa.addEventListener("pointermove", mover);
    asa.addEventListener("pointerup", soltar);
  });
  asa.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { e.preventDefault(); aplicar(ancho + (invertir ? 20 : -20)); }
    if (e.key === "ArrowRight") { e.preventDefault(); aplicar(ancho + (invertir ? -20 : 20)); }
  });
  return asa;
}

