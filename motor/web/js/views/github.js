// Respaldo en GitHub (Conexiones › GitHub y el propio de cada sistema) y el interruptor «subir uxyngraphar a git» de un
// proyecto. El token nunca vuelve del servidor: solo sus 4 últimos caracteres. Sin token nuevo se conserva el guardado.

import { obtener, enviar } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, boton, insignia, avisar, confirmar, dialogo, vaciar } from "../ui.js";

const fecha = (iso) => (iso ? new Date(iso).toLocaleString(getLocale(), { dateStyle: "medium", timeStyle: "short" }) : "");
export const GENERAL = "general";

// Insignia y frase del último respaldo.
export function estadoRespaldo(est) {
  if (!est || !est.intento) return { insignia: insignia("aún sin respaldos"), texto: "Todavía no se ha hecho ningún respaldo." };
  if (est.resultado === "error") {
    return { insignia: insignia("error", "mal"), texto: `Falló el ${fecha(est.intento)}: ${est.error}` };
  }
  return { insignia: insignia("al día", "bien"),
    texto: `Último respaldo: ${fecha(est.ultimo_ok)}${est.resultado === "sin_cambios" ? " (sin cambios)" : ""}.` };
}

// Página de GitHub para crear el token con todo listo: nombre, descripción, caducidad (1 año) y el permiso
// «Contents: Read and write» (y el dueño del repositorio si ya se pegó la URL). GitHub no deja marcar el repositorio
// desde la URL: la persona lo elige en «Repository access › Only select repositories». Igual que `url_token` del kit.
const URL_REPO = /^(?:https?:\/\/)?(?:www\.)?(?:git@)?github\.com[/:]([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+?)(?:\.git)?\/?$/;
export function urlToken(repo, destino = GENERAL) {
  const m = URL_REPO.exec(String(repo || "").trim());
  const [dueno, nombre] = m ? [m[1], m[2]] : ["", ""];
  const hoy = new Date().toISOString().slice(0, 10);
  const base = `uxyngraphar ${nombre || (destino === GENERAL ? "respaldo" : destino)}`;
  const q = new URLSearchParams({
    name: `${base.slice(0, 40 - hoy.length - 1)} ${hoy}`,
    description: `${nombre ? `Respaldo de uxyngraphar en ${dueno}/${nombre}. ` : "Respaldo de uxyngraphar. "}Dale acceso solo a ese repositorio (Only select repositories).`,
    expires_in: "366",
    contents: "write",
    metadata: "read",
  });
  if (dueno) q.set("target_name", dueno);
  return `https://github.com/settings/personal-access-tokens/new?${q.toString().replace(/\+/g, "%20")}`;
}

// Ayuda del token: botón a GitHub, 3 pasos y el aviso de dar acceso solo a ese repositorio.
function ayudaToken(url, destino) {
  const enlace = h("a", { class: "boton pequeno", target: "_blank", rel: "noopener noreferrer", texto: "Crear token en GitHub ↗" });
  const repoTexto = h("b");
  const actualizar = () => {
    enlace.href = urlToken(url.value, destino);
    const m = URL_REPO.exec(url.value.trim());
    repoTexto.textContent = m ? `${m[1]}/${m[2]}` : "el repositorio del respaldo";
  };
  url.addEventListener("input", actualizar);
  actualizar();
  return h("div", { class: "pila" },
    h("div", { class: "fila" }, enlace,
      h("span", { class: "tenue", texto: "Se abre con el nombre, la caducidad y el permiso «Contents: Read and write» ya puestos." })),
    h("ol", { class: "tenue" },
      h("li", {}, "En «Repository access» elige «Only select repositories» y marca solo ", repoTexto,
        " (GitHub no deja dejarlo marcado desde aquí)."),
      h("li", { texto: "Pulsa «Generate token», cópialo y pégalo aquí abajo." })),
    h("div", { class: "banda aviso", role: "note", style: "display:block" },
      h("b", { texto: "Recomendado: " }),
      "da acceso al token SOLO al repositorio donde se guardarán tus sistemas de uxyngraphar, no a todos tus repositorios. ",
      "Si el token se filtrara, no expondría nada más."));
}

// Formulario de un destino: «general» o el id de un sistema. `alCambiar` se llama tras guardar, quitar o respaldar.
export function formularioGithub({ destino = GENERAL, cfg, estado, frecuencias, alCambiar }) {
  const esGeneral = destino === GENERAL;
  const url = h("input", { type: "url", value: cfg?.repo || "", placeholder: "https://github.com/tu-usuario/mis-sistemas",
    "aria-label": "URL del repositorio", autocomplete: "off", spellcheck: "false" });
  const token = h("input", { type: "password", value: "", autocomplete: "new-password", "aria-label": "Token de GitHub",
    placeholder: cfg?.token_guardado ? `Guardado (termina en ${cfg.token_final || "····"}). Déjalo vacío para conservarlo` : "github_pat_…" });
  const frecuencia = h("select", { "aria-label": "Frecuencia" },
    (frecuencias || []).map((f) => h("option", { value: f.id, texto: f.nombre, selected: (cfg?.frecuencia || "cambio") === f.id })));
  const conexion = h("div", { "aria-live": "polite" });
  const resultado = h("div");
  const pintarEstado = (est) => {
    const e = estadoRespaldo(est);
    vaciar(resultado, h("div", { class: "fila" }, e.insignia, h("span", { class: "tenue", texto: e.texto }),
      est?.url ? h("a", { href: est.url, target: "_blank", rel: "noopener noreferrer", texto: "Ver en GitHub" }) : null));
  };
  if (cfg) pintarEstado(estado);

  // Resultado de «Probar conexión» a la vista (no solo un aviso que se va): qué pasa y qué hacer.
  const pintarConexion = (r, error) => vaciar(conexion, error
    ? h("div", { class: "banda mal", role: "alert", style: "display:block" }, h("b", { texto: "La conexión falla: " }), error)
    : h("div", { class: `banda ${r.aviso ? "aviso" : "bien"}`, style: "display:block" },
      h("b", { texto: `Conexión correcta con ${r.repo}` }),
      ` (${r.privado ? "privado" : "público"}): ${r.escritura ? "puede leer y escribir" : "puede leer"}.`,
      r.aviso ? ` ${r.aviso}` : ""));
  const datos = () => ({ destino, repo: url.value.trim(), token: token.value.trim(), frecuencia: frecuencia.value });
  const comprobar = async (cuerpo) => {
    try {
      pintarConexion(await enviar("/api/github/test", cuerpo));
      return true;
    } catch (e) {
      pintarConexion(null, e.message);
      return false;
    }
  };
  const guardar = async () => {
    if (!url.value.trim()) return avisar("Pega la URL de tu repositorio de GitHub", "mal");
    if (!cfg?.token_guardado && !token.value.trim()) return avisar("Pega el token de GitHub", "mal");
    await enviar("/api/github/save", datos());
    token.value = "";
    const ok = await comprobar({ destino });   // con lo recién guardado
    avisar(ok ? "Respaldo guardado y conexión comprobada" : "Guardado, pero la conexión falla: mira el detalle", ok ? "bien" : "mal");
    if (ok) alCambiar?.();
  };
  const probar = async () => {
    if (!url.value.trim()) return avisar("Pega la URL de tu repositorio de GitHub", "mal");
    if (!cfg?.token_guardado && !token.value.trim()) return avisar("Pega el token de GitHub", "mal");
    await comprobar(datos());
  };
  const respaldar = async () => {
    try {
      const r = await enviar("/api/github/backup", { destino });
      avisar(r.commit ? `Respaldo hecho: ${r.cambiados} cambio(s)` : "Sin cambios desde el último respaldo", "bien");
      if (r.omitidos?.length) avisar(`Omitidos por seguridad: ${r.omitidos.join(", ")}`);
    } catch (e) { avisar(e.message, "mal"); }
    alCambiar?.();
  };
  const quitar = async () => {
    const ok = await confirmar({ titulo: esGeneral ? "Quitar el respaldo en GitHub" : "Volver a la configuración general",
      texto: esGeneral ? "Se deja de respaldar. Lo ya subido sigue en GitHub y el token se borra de este equipo."
        : "Este sistema dejará de usar su propio repositorio y volverá a respaldarse con la configuración general. Lo ya subido sigue en GitHub.",
      si: esGeneral ? "Quitar" : "Usar la general", peligro: esGeneral });
    if (!ok) return;
    await enviar("/api/github/remove", { destino });
    avisar(esGeneral ? "Respaldo quitado" : "Vuelve a usar la configuración general");
    alCambiar?.();
  };

  return h("div", { class: "pila" },
    h("label", { class: "campo" }, "Repositorio de GitHub", url,
      h("span", { class: "tenue", texto: esGeneral ? "Mejor uno privado y solo para esto: se guardan tus sistemas en sistemas/ y tus flujos en flujos/. Público o privado, funciona igual."
        : "Este sistema se guardará en la raíz de este repositorio y dejará de ir en el respaldo general." })),
    ayudaToken(url, destino),
    h("label", { class: "campo" }, "Token", token,
      h("span", { class: "tenue", texto: "Se guarda solo en este equipo (privado) y no se vuelve a mostrar." })),
    h("label", { class: "campo" }, "Cuándo respaldar", frecuencia),
    h("div", { class: "acciones" },
      boton("Guardar", guardar, { clase: "primario pequeno" }),
      boton("Probar conexión", probar, { clase: "pequeno" }),
      cfg ? boton("Respaldar ahora", respaldar, { clase: "pequeno", icono: "subir" }) : null,
      cfg ? boton(esGeneral ? "Quitar" : "Usar la configuración general", quitar, { clase: esGeneral ? "peligro pequeno" : "pequeno fantasma" }) : null),
    conexion,
    resultado);
}

// Diálogo con el respaldo propio de un sistema (menú de «Mis sistemas»).
export async function dialogoGithubSistema(id, titulo) {
  const cuerpo = h("div", { class: "pila" });
  const pintar = async () => {
    const c = await obtener("/api/github");
    const propio = c.sistemas[id];
    vaciar(cuerpo,
      h("div", { class: "banda acento", style: "display:block" }, propio
        ? "Este sistema usa su propio repositorio."
        : c.general ? `Ahora se respalda con la configuración general (${c.general.repo}). Rellena esto para darle su propio repositorio.`
          : "Aún no tienes respaldo general (Cuenta › GitHub). Puedes darle a este sistema su propio repositorio aquí."),
      formularioGithub({ destino: id, cfg: propio ? { ...propio } : null, estado: propio?.estado, frecuencias: c.frecuencias, alCambiar: pintar }));
  };
  await pintar();
  await dialogo({ titulo: `Respaldo en GitHub: ${titulo || id}`, contenido: cuerpo, cancelar: "Cerrar" });
}

// Sección «GitHub» de Conexiones: el respaldo general y la lista de sistemas con repositorio propio.
export async function seccionGithub({ recargar }) {
  const c = await obtener("/api/github");
  const propios = Object.entries(c.sistemas);
  return h("div", { class: "tarjeta pila" },
    h("div", { class: "fila separada" }, h("h2", { texto: "GitHub" }),
      c.general ? insignia("conectado", "bien") : insignia("sin configurar", "nota")),
    h("p", { class: "tenue", texto: "Guarda automáticamente una copia de todos tus sistemas de gobernanza y tus flujos en un repositorio de GitHub. Cada respaldo es un commit con lo que cambió." }),
    formularioGithub({ destino: GENERAL, cfg: c.general, estado: c.estado_general, frecuencias: c.frecuencias, alCambiar: recargar }),
    h("details", {}, h("summary", { texto: propios.length ? `Sistemas con repositorio propio (${propios.length})` : "Sistemas con repositorio propio" }),
      h("p", { class: "tenue", texto: "Para darle a un sistema su propio repositorio y token: «Mis sistemas» › ⋯ › «Respaldo en GitHub…»." }),
      propios.length ? h("ul", { class: "lista" }, propios.map(([id, p]) => h("li", { class: "fila separada" },
        h("span", {}, h("b", { texto: id }), h("span", { class: "tenue", texto: ` · ${p.repo}` })),
        h("div", { class: "fila" }, estadoRespaldo(p.estado).insignia,
          boton("Configurar", async () => { await dialogoGithubSistema(id, id); recargar(); }, { clase: "pequeno" }))))) : null),
    h("p", { class: "tenue", texto: "Los respaldos programados se hacen mientras el panel está abierto o al usar uxyngraphar en la terminal. Nunca se suben tokens ni archivos .env o llaves." }));
}

// Interruptor del proyecto: «Subir uxyngraphar a git».
export async function interruptorGit(ruta, registrado) {
  let est;
  try { est = await obtener("/api/repo/git", { repo: ruta }); } catch { return null; }
  const casilla = h("input", { type: "checkbox", role: "switch", checked: !est.ignorado, disabled: !registrado,
    "aria-label": `Subir la carpeta ${est.carpeta}/ a git` });
  const detalle = h("span", { class: "tenue" });
  const pintar = () => {
    casilla.checked = !est.ignorado;
    detalle.textContent = est.ignorado ? `git ignora ${est.carpeta}/ (en ${est.archivo})` : `${est.carpeta}/ se sube con tu proyecto`;
  };
  pintar();
  casilla.addEventListener("change", async () => {
    const ignorar = !casilla.checked;
    casilla.disabled = true;
    try {
      est = await enviar("/api/repo/git", { repo: ruta, ignorar });
      if (ignorar && est.seguidos) {
        const ok = await confirmar({ titulo: "git ya tenía estos archivos",
          texto: `git ya seguía ${est.seguidos} archivo(s) de ${est.carpeta}/. Para que dejen de subirse hay que sacarlos del índice de git (no se borra nada de tu disco; en el próximo commit desaparecen del repositorio).`,
          si: "Dejar de seguirlos" });
        if (ok) est = await enviar("/api/repo/git", { repo: ruta, ignorar: true, dejar_de_seguir: true });
      }
      avisar(est.ignorado ? `Listo: ${est.carpeta}/ no se subirá a git` : `Listo: ${est.carpeta}/ se subirá a git`, "bien");
    } catch (e) {
      avisar(e.message, "mal");
    } finally {
      casilla.disabled = !registrado;
      pintar();
    }
  });
  return h("label", { class: "interruptor fuerte", title: registrado ? "" : "Añade el proyecto a «Mis proyectos» para cambiarlo" },
    casilla, h("span", { texto: "Subir uxyngraphar a git" }), detalle);
}
