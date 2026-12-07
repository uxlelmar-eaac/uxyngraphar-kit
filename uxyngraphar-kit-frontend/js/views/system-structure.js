// Structure of a system: what each piece is (core files and skeleton folders), how many folders and
// files it has and which uxyngraphar layer each path belongs to. Used by the file review. Same as the
// web (uxyngraphar-frontend, creator/systemStructure.ts).

import { t } from "../i18n/index.js";

/** What each known piece of a governance system is (core files and skeleton folders). */
export const WHAT_IS = {
  get "sistema.uxyn.json"() { return t("structure.what.manifest"); },
  get "readme.uxyn.md"() { return t("structure.what.readme"); },
  get "sistema.uxyn.md"() { return t("structure.what.system"); },
  get "limites.uxyn.md"() { return t("structure.what.limits"); },
  get "permisos.uxyn.md"() { return t("structure.what.permissions"); },
  get "memorias.uxyn.md"() { return t("structure.what.memories"); },
  get "HERRAMIENTAS.md"() { return t("structure.what.tools"); },
  get "CHANGELOG.md"() { return t("structure.what.changelog"); },
  get proceso() { return t("structure.what.process"); },
  get skills() { return t("structure.what.skills"); },
  get prompts() { return t("structure.what.prompts"); },
  get config() { return t("structure.what.config"); },
  get plantillas() { return t("structure.what.templates"); },
  get referencia() { return t("structure.what.reference"); },
  get ejemplos() { return t("structure.what.examples"); },
  get pruebas() { return t("structure.what.tests"); },
  get scripts() { return t("structure.what.scripts"); },
};

/** How many folders and files a list of paths has. */
export function countStructure(paths) {
  const folders = new Set();
  for (const r of paths) {
    const parts = r.split("/");
    for (let i = 1; i < parts.length; i++) folders.add(parts.slice(0, i).join("/"));
  }
  return { carpetas: folders.size, archivos: paths.length };
}

// -- uxyngraphar layers ---------------------------------------------------------------
// What part of a system comes from the uxyngraphar frame and what belongs to the system. The same lists as
// `_base/scripts/uxyn/uxyn_base.py` (NUCLEO, INTEGRIDAD and PIEZAS) and the web (creator/systemStructure.ts).

/** Core files: every system has them (plus the integrity footprint). */
export const CORE_FILES = ["sistema.uxyn.json", "readme.uxyn.md", "sistema.uxyn.md", "memorias.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "integridad.uxyn.json"];
/** Paths of the standard pieces (optional, with a fixed shape). */
export const PIECES = ["proceso", "skills", "COMPONENTES.md", "HERRAMIENTAS.md", "andamiaje", "plantillas", "referencia",
  "ejemplos", "pruebas", "CHANGELOG.md"];
/** Common scripts the generator copies unchanged into every system. */
export const COMMON_SCRIPTS = "scripts/uxyn";

export const LAYERS = {
  nucleo: { get nombre() { return t("structure.layer.core_name"); }, get que() { return t("structure.layer.core"); } },
  estandar: { get nombre() { return t("structure.layer.standard_name"); }, get que() { return t("structure.layer.standard"); } },
  comun: { get nombre() { return t("structure.layer.common_name"); }, get que() { return t("structure.layer.common"); } },
  propio: { get nombre() { return t("structure.layer.own_name"); }, get que() { return t("structure.layer.own"); } },
};

/** Which layer a path (file or folder) belongs to: "nucleo", "estandar", "comun" or "propio". */
export function layerOf(rel) {
  const path = String(rel || "").replace(/\/+$/, "");
  if (CORE_FILES.includes(path)) return "nucleo";
  if (path === "scripts" || path === COMMON_SCRIPTS || path.startsWith(`${COMMON_SCRIPTS}/`)) return "comun";
  const first = path.split("/")[0];
  if (PIECES.includes(first)) return "estandar";
  return "propio";
}

/** How many files there are per layer. */
export function countLayers(paths) {
  const n = { nucleo: 0, estandar: 0, comun: 0, propio: 0 };
  for (const r of paths) n[layerOf(r)] += 1;
  return n;
}

// Spanish aliases (1.x compatibility): still imported by unmigrated views.
export { WHAT_IS as QUE_ES, countStructure as contarEstructura, CORE_FILES as NUCLEO, PIECES as PIEZAS, COMMON_SCRIPTS as COMUN, LAYERS as CAPAS, layerOf as capaDe, countLayers as contarCapas };
