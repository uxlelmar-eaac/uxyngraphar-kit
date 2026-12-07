/** creator-home.attachments - reading dropped files/zips into text attachments for the agent.
 * `estricto`, `esBasura` and the MAX_* constants live in creator-home.js (same family). */
import { enviar, obtener } from "../api.js";
import { h, clear, button, notify, icon } from "../ui.js";
import { record } from "../log.js";
import { ayudaSinIA, mensajeAgente, nuevoIdProgreso, trabajando } from "./agent-chat.js";
import { estricto, esBasura, MAX_ADJUNTOS, MAX_CARACTERES_ADJUNTO } from "./creator-home.js";
import { t } from "../i18n/index.js";

export function comoTexto(datos) {
  try {
    const texto = estricto.decode(datos);
    return texto.includes("\u0000") ? null : texto;
  } catch {
    return null;
  }
}

export function prioridad(ruta) {
  const nombre = (String(ruta).split("/").pop() || "").toLowerCase();
  if (/^(readme|sistema|agents?|claude|contributing)(\.|$)/.test(nombre)) return 0;
  if (/\.(md|mdx|txt|rst|adoc)$/.test(nombre)) return 1;
  if (/\.(json|ya?ml|toml|ini|cfg)$/.test(nombre)) return 2;
  if (/\.(ts|tsx|js|jsx|mjs|py|go|rs|java|kt|swift|rb|php|cs|c|cpp|h|vue|svelte|sql|sh|css|scss|html)$/.test(nombre)) return 3;
  return 4;
}

export async function inflar(datos) {
  if (typeof DecompressionStream === "undefined") throw new Error(t("att.no_deflate"));
  const stream = new Blob([datos]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

export async function leerZip(blob) {
  const b = new Uint8Array(await blob.arrayBuffer());
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let end = -1;
  for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i--) {
    if (v.getUint32(i, true) === 0x06054b50) { end = i; break; }
  }
  if (end < 0) throw new Error(t("att.not_zip"));
  const total = v.getUint16(end + 10, true);
  let p = v.getUint32(end + 16, true);
  if (total === 0xffff || p === 0xffffffff || total > 50000) throw new Error(t("att.too_big"));
  const archivos = [];
  let ignorados = 0;
  for (let n = 0; n < total; n++) {
    if (p + 46 > b.length || v.getUint32(p, true) !== 0x02014b50) throw new Error(t("att.corrupt"));
    const banderas = v.getUint16(p + 8, true);
    const metodo = v.getUint16(p + 10, true);
    const comprimido = v.getUint32(p + 20, true);
    const largoNombre = v.getUint16(p + 28, true);
    const extra = v.getUint16(p + 30, true);
    const comentario = v.getUint16(p + 32, true);
    const local = v.getUint32(p + 42, true);
    const ruta = new TextDecoder(banderas & 0x0800 ? "utf-8" : "latin1").decode(b.subarray(p + 46, p + 46 + largoNombre));
    p += 46 + largoNombre + extra + comentario;
    if (ruta.endsWith("/")) continue;
    if (esBasura(ruta)) { ignorados++; continue; }
    if (banderas & 0x1 || (metodo !== 0 && metodo !== 8)) continue;
    const inicio = local + 30 + v.getUint16(local + 26, true) + v.getUint16(local + 28, true);
    const crudo = b.subarray(inicio, inicio + comprimido);
    archivos.push({ ruta, datos: metodo === 0 ? crudo : await inflar(crudo) });
  }
  return { archivos, ignorados };
}

export async function leerAdjuntos(archivos, actuales = []) {
  const rechazados = [];
  const zips = [];
  let ignorados = 0;
  const candidatos = [];
  for (const archivo of archivos) {
    const nombre = archivo.webkitRelativePath || archivo.name;
    if (esBasura(nombre)) { ignorados++; continue; }
    if (/\.zip$/i.test(nombre)) {
      try {
        const z = await leerZip(archivo);
        ignorados += z.ignorados;
        zips.push({ nombre, tomados: 0, total: z.archivos.length });
        for (const a of z.archivos) candidatos.push({ nombre: `${nombre}/${a.ruta}`, datos: a.datos, zip: nombre });
      } catch {
        rechazados.push({ nombre, motivo: "zip" });
      }
      continue;
    }
    if (archivo.size > MAX_CARACTERES_ADJUNTO * 4) { rechazados.push({ nombre, motivo: "grande" }); continue; }
    candidatos.push({ nombre, datos: new Uint8Array(await archivo.arrayBuffer()), zip: null });
  }
  candidatos.sort((a, b) => Number(!!a.zip) - Number(!!b.zip) || prioridad(a.nombre) - prioridad(b.nombre) || a.datos.length - b.datos.length);
  const added = [];
  const nombres = new Set(actuales.map((a) => a.nombre));
  let total = actuales.reduce((n, a) => n + a.contenido.length, 0);
  for (const c of candidatos) {
    if (nombres.has(c.nombre)) continue;
    const contenido = comoTexto(c.datos);
    if (contenido === null) { rechazados.push({ nombre: c.nombre, motivo: "binario" }); continue; }
    if (contenido.length > MAX_CARACTERES_ADJUNTO) { rechazados.push({ nombre: c.nombre, motivo: "grande" }); continue; }
    if (actuales.length + added.length >= MAX_ADJUNTOS || total + contenido.length > MAX_CARACTERES_ADJUNTO) {
      rechazados.push({ nombre: c.nombre, motivo: "limite" });
      continue;
    }
    total += contenido.length;
    nombres.add(c.nombre);
    added.push({ nombre: c.nombre, contenido });
    if (c.zip) zips.find((z) => z.nombre === c.zip).tomados++;
  }
  return { added, rechazados, ignorados, zips };
}

export function describirAdjuntos(r) {
  const partes = r.zips.map((z) => z.tomados === z.total
    ? t("att.zip_all", { name: z.nombre, count: z.tomados })
    : t("att.zip_some", { name: z.nombre, taken: z.tomados, total: z.total }));
  const count = (m) => r.rechazados.filter((x) => x.motivo === m).length;
  const binarios = count("binario");
  const grandes = count("grande");
  const limite = count("limite");
  const malos = r.rechazados.filter((x) => x.motivo === "zip").map((x) => x.nombre);
  if (binarios) partes.push(t("att.rejected_binary", { count: binarios }));
  if (grandes) partes.push(t("att.rejected_big", { count: grandes }));
  if (limite) partes.push(t("att.rejected_limit", { count: limite, max_files: MAX_ADJUNTOS }));
  if (r.ignorados) partes.push(t("att.ignored", { count: r.ignorados }));
  if (malos.length) partes.push(t("att.broken", { list: malos.join(", ") }));
  return partes.join(" ");
}

export function agruparAdjuntos(adjuntos) {
  const grupos = new Map();
  for (const a of adjuntos) {
    const zip = a.nombre.match(/^(.*?\.zip)\//i);
    const clave = zip ? zip[1] : a.nombre.includes("/") ? `${a.nombre.split("/")[0]}/` : a.nombre;
    if (!grupos.has(clave)) grupos.set(clave, []);
    grupos.get(clave).push(a);
  }
  return [...grupos].map(([clave, archivos]) => ({ clave, archivos }));
}
