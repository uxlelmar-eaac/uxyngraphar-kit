// Inicio: alertas del núcleo, sistemas en curso y atajos hacia agentes locales (1.7.0).

import { obtener, enviar, catalogo } from "../api.js";
import { h, cabecera, boton, insignia, avisar } from "../ui.js";
import { t } from "../i18n/index.js";
import { agregarProyectos } from "../explorer.js";
import { tarjetaProyecto } from "./projects.js";
import { resolverEstado, leerOrigen, desdePendientes } from "./creator-state.js";

export const conSesion = (cuenta) => Boolean(cuenta && cuenta.tipo && cuenta.tipo !== "ninguna");

async function tarjetaSistemaEnCurso(m, ir, proyectos, publicado = false) {
  const enProyecto = (proyectos || [])
    .filter((p) => p.existe && (p.sistemas || []).includes(m.id))
    .map((p) => p.nombre);
  let pendientes = desdePendientes(null);
  try {
    pendientes = desdePendientes(await obtener("/api/catalog/pending", { id: m.id }));
  } catch { /* */ }
  const estado = resolverEstado({
    tieneSistema: true,
    propuestas: 0,
    errores: pendientes.errores,
    marcadores: pendientes.marcadores,
    siguiente: pendientes.siguiente,
    listo: pendientes.listo,
    valido: pendientes.valido,
    alDia: true,
    enEquipo: true,
    enProyecto,
    publicado,
    origen: leerOrigen(m.id),
  });
  return h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" },
      h("div", {}, h("h3", { texto: m.titulo || m.id }), h("code", { class: "tenue", texto: m.id })),
      insignia(estado.ciclo.etiqueta)),
    h("p", { class: "tenue", texto: estado.detalle }),
    estado.ciclo.siguienteCiclo ? h("p", { class: "tenue", texto: estado.ciclo.siguienteCiclo }) : null,
    h("div", { class: "fila" },
      enProyecto.length ? insignia(t("home.badge.installed"), "bien") : insignia(t("home.badge.device"), "bien"),
      publicado ? insignia(t("home.badge.market"), "acento") : null,
      (m.errores || []).length ? insignia(t("home.badge.missing"), "nota") : null),
    h("div", { class: "acciones" },
      boton(t("home.open_editor"), () => ir("editor", { sistema: m.id }), { clase: "primario pequeno", icono: "editar" })));
}

export async function vista(_params, { ir }) {
  const [lista, cat, herramienta, cuenta] = await Promise.all([
    obtener("/api/projects"),
    catalogo(true).catch(() => []),
    obtener("/api/tool"),
    obtener("/api/account").catch(() => null),
  ]);
  const sesion = conSesion(cuenta);
  let borradores = [];
  if (sesion) {
    try { borradores = await obtener("/api/creator/drafts"); } catch { /* sin red o sesión caducada */ }
  }

  const conActualizacion = lista.filter((p) => p.actualizables > 0);
  const alterados = lista.filter((p) => p.alterados > 0);
  const atencion = [...new Set([...alterados, ...conActualizacion])];

  const nueva = h("div", { class: "pila" });
  const BOTON = {
    actualizar: [t("home.notice.update"), () => ir("account")],
    reparar: [t("home.notice.repair"), async () => { await enviar("/api/tool/repair", { proyectos: true }); avisar(t("home.notice.repaired")); ir("home"); }],
    abrir: [(a) => a?.ruta ? t("home.notice.open_project") : t("home.notice.open"), (a) => (a?.ruta ? ir("project", { ruta: a.ruta }) : ir("connections"))],
  };
  obtener("/api/notices").then((avisos) => {
    nueva.replaceChildren(...avisos.map((a) => {
      const mal = a.tipo === "interrumpida" || a.tipo === "flujo" || a.tipo === "integridad" || a.tipo === "protecciones";
      const accion = BOTON[a.accion];
      let etiqueta = "Abrir";
      let fn = () => ir("conexiones");
      if (accion) {
        etiqueta = typeof accion[0] === "function" ? accion[0](a) : accion[0];
        fn = () => accion[1](a);
      }
      return h("div", { class: `banda ${mal ? "mal" : "acento"}` },
        h("b", { texto: a.mensaje }), h("span", { class: "espacio" }),
        boton(etiqueta, fn, { clase: "primario pequeno" }));
    }));
  }).catch(() => {});

  const idsLocales = new Set(cat.map((m) => m.id));
  const publicadoDe = (slug) => {
    const b = (borradores || []).find((x) => x.slug === slug);
    return !!(b && (b.version_publicada || b.publicado));
  };
  const soloWeb = (borradores || []).filter((b) => !idsLocales.has(b.slug));
  const enCurso = [
    ...cat.slice(0, 8),
    ...soloWeb.slice(0, 4).map((b) => ({
      id: b.slug,
      titulo: b.titulo || b.slug,
      errores: [],
      soloWeb: true,
      publicado: !!(b.version_publicada || b.publicado),
    })),
  ];

  const rejillaSistemas = h("div", { class: "rejilla" });
  if (enCurso.length) {
    const tarjetas = await Promise.all(enCurso.map(async (m) => {
      if (m.soloWeb) {
        return h("div", { class: "tarjeta tarjeta-item" },
          h("div", { class: "fila separada" },
            h("h3", { texto: m.titulo }),
            h("span", { class: "fila" },
              insignia("web", "acento"),
              m.publicado ? insignia("mercado", "acento") : null)),
          h("p", { class: "tenue", texto: "Borrador en la web. Tráelo al equipo desde Sistemas." }),
          h("div", { class: "acciones" },
            boton("Abrir en Editor", () => ir("editor", { sistema: m.id }), { clase: "primario pequeno", icono: "editar" })));
      }
      return tarjetaSistemaEnCurso(m, ir, lista, publicadoDe(m.id));
    }));
    rejillaSistemas.append(...tarjetas);
  }

  return h("div", {},
    cabecera("Inicio", "Estado del núcleo, sistemas en curso y tus agentes locales. uxyn (chat con IA) está en la web."),
    nueva,
    h("div", { class: "seccion" },
      h("div", { class: "fila separada" },
        h("h2", { texto: "Sistemas en curso" }),
        boton("Nuevo sistema", () => ir("creador"), { clase: "pequeno", icono: "mas" })),
      enCurso.length
        ? rejillaSistemas
        : h("div", { class: "tarjeta" },
          h("p", { texto: "Aún no hay sistemas en este equipo." }),
          h("p", { class: "tenue", texto: "Crea el esqueleto aquí, impórtalo, o usa tu agente local / uxyn en la web." }),
          boton("Crear sistema", () => ir("creador"), { clase: "primario", icono: "mas" }))),
    h("div", { class: "seccion" }, h("h2", { texto: "Atajos" }),
      h("div", { class: "rejilla" },
        boton("Editor", () => ir("editor"), { clase: "grande", icono: "editar" }),
        boton("Agentes", () => ir("agentes"), { clase: "grande", icono: "conexiones" }),
        boton("Sistemas", () => ir("mis-sistemas"), { clase: "grande", icono: "carpeta" }),
        boton("Añadir un proyecto", async () => { if ((await agregarProyectos()).length) ir("proyectos"); }, { clase: "grande", icono: "mas" }),
      )),
    atencion.length ? h("div", { class: "seccion" }, h("h2", { texto: "Proyectos que necesitan atención" }),
      h("div", { class: "rejilla" }, atencion.map((p) => tarjetaProyecto(p, ir)))) : null,
    !lista.length ? h("div", { class: "seccion tarjeta" }, h("h2", { texto: "Empieza por añadir tus proyectos" }),
      h("p", { class: "tenue", texto: "Elige la carpeta de un proyecto (o una carpeta que contenga varios) y el panel los encontrará." }),
      boton("Añadir proyectos", async () => { if ((await agregarProyectos()).length) ir("proyectos"); }, { clase: "primario", icono: "mas" })) : null,
    h("p", { class: "tenue", style: "margin-top:28px", texto: `uxyngraphar ${herramienta.version}` + (herramienta.instalada ? "" : " · copia del repositorio") }),
  );
}
