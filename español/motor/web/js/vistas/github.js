// Respaldo en GitHub (Conexiones › GitHub y el propio de cada sistema) y el interruptor «subir uxyngraphar a git» de un
// proyecto. El token nunca vuelve del servidor: solo sus 4 últimos caracteres. Sin token nuevo se conserva el guardado.

import { obtener, enviar } from "../api.js";
import { h, boton, insignia, avisar, confirmar, dialogo, vaciar } from "../ui.js";

const fecha = (iso) => (iso ? new Date(iso).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" }) : "");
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

// Formulario de un destino: «general» o el id de un sistema. `alCambiar` se llama tras guardar, quitar o respaldar.
export function formularioGithub({ destino = GENERAL, cfg, estado, frecuencias, alCambiar }) {
  const esGeneral = destino === GENERAL;
  const url = h("input", { type: "url", value: cfg?.repo || "", placeholder: "https://github.com/tu-usuario/mis-sistemas",
    "aria-label": "URL del repositorio", autocomplete: "off", spellcheck: "false" });
  const token = h("input", { type: "password", value: "", autocomplete: "new-password", "aria-label": "Token de GitHub",
    placeholder: cfg?.token_guardado ? `Guardado (termina en ${cfg.token_final || "····"}). Déjalo vacío para conservarlo` : "github_pat_…" });
  const frecuencia = h("select", { "aria-label": "Frecuencia" },
    (frecuencias || []).map((f) => h("option", { value: f.id, texto: f.nombre, selected: (cfg?.frecuencia || "cambio") === f.id })));
  const resultado = h("div");
  const pintarEstado = (est) => {
    const e = estadoRespaldo(est);
    vaciar(resultado, h("div", { class: "fila" }, e.insignia, h("span", { class: "tenue", texto: e.texto }),
      est?.url ? h("a", { href: est.url, target: "_blank", rel: "noopener noreferrer", texto: "Ver en GitHub" }) : null));
  };
  if (cfg) pintarEstado(estado);

  const datos = () => ({ destino, repo: url.value.trim(), token: token.value.trim(), frecuencia: frecuencia.value });
  const guardar = async () => {
    if (!url.value.trim()) return avisar("Pega la URL de tu repositorio de GitHub", "mal");
    if (!cfg?.token_guardado && !token.value.trim()) return avisar("Pega el token de GitHub", "mal");
    await enviar("/api/github/guardar", datos());
    token.value = "";
    avisar("Respaldo guardado", "bien");
    alCambiar?.();
  };
  const probar = async () => {
    if (!url.value.trim()) return avisar("Pega la URL de tu repositorio de GitHub", "mal");
    try {
      const r = await enviar("/api/github/probar", datos());
      avisar(`Conexión correcta con ${r.repo}${r.aviso ? `. ${r.aviso}` : ""}`, r.aviso ? "" : "bien");
    } catch (e) { avisar(e.message, "mal"); }
  };
  const respaldar = async () => {
    try {
      const r = await enviar("/api/github/respaldar", { destino });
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
    await enviar("/api/github/quitar", { destino });
    avisar(esGeneral ? "Respaldo quitado" : "Vuelve a usar la configuración general");
    alCambiar?.();
  };

  return h("div", { class: "pila" },
    h("label", { class: "campo" }, "Repositorio de GitHub", url,
      h("span", { class: "tenue", texto: esGeneral ? "Mejor uno privado y solo para esto: se guardan tus sistemas en sistemas/ y tus flujos en flujos/."
        : "Este sistema se guardará en la raíz de este repositorio y dejará de ir en el respaldo general." })),
    h("label", { class: "campo" }, "Token", token,
      h("span", { class: "tenue" }, "Un token de GitHub con permiso «Contents: Read and write» en ese repositorio. ",
        h("a", { href: "https://github.com/settings/personal-access-tokens/new", target: "_blank", rel: "noopener noreferrer", texto: "Crear token" }))),
    h("label", { class: "campo" }, "Cuándo respaldar", frecuencia),
    h("div", { class: "acciones" },
      boton("Guardar", guardar, { clase: "primario pequeno" }),
      boton("Probar conexión", probar, { clase: "pequeno" }),
      cfg ? boton("Respaldar ahora", respaldar, { clase: "pequeno", icono: "subir" }) : null,
      cfg ? boton(esGeneral ? "Quitar" : "Usar la configuración general", quitar, { clase: esGeneral ? "peligro pequeno" : "pequeno fantasma" }) : null),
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
          : "Aún no tienes respaldo general (Conexiones › GitHub). Puedes darle a este sistema su propio repositorio aquí."),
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
