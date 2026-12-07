/** workshop.list - installs the systems list, the work area and the deliver/output block on the state `s`.
 * The `s.*` members are the creator-systems family state contract (set in creator-systems.js). */
import { catalogo, obtener, enviar } from "../api.js";
import { getLocale } from "../i18n/index.js";
import { h, clear, button, badge, icon, notify, notifyWithAction, dialog, menu } from "../ui.js";
import { eliminarSistemas } from "./my-systems.js";
import { descargarZipSistema, instalarEnProyecto, publicarEnMercado } from "./creator-editor.js";
import { sincronizarBorrador } from "./creator.js";
import { crearSistema } from "./creator-editor.create.js";
import { leerOrigen } from "./creator-state.js";
import { t } from "../i18n/index.js";
import { ARCHIVOS_PROPOSITO, ARCHIVOS_REGLAS, PASO, CLAVE_ARCHIVADOS, pasoDeArchivo, insigniasDonde } from "./creator-systems.steps.js";

export function instalar_lista(s) {

async function trabajoEntregar() {
    const donde = await s.dondeEsta(s.idAbierto);
    const id = s.idAbierto;
    const idDeSync = (r) => r?.slug || r?.id || id;
    const traer = async () => {
      s.cache.cat = null;
      await sincronizarBorrador("bajar", id, s.zonaSalidaDetalle, async (r) => {
        await s.catLocal(true);
        await s.pintarFranjas();
        s.abrir(idDeSync(r));
      });
    };
    const subir = async () => {
      s.cache.borradores = null;
      await sincronizarBorrador("subir", id, s.zonaSalidaDetalle, async () => {
        await s.pintarFranjas();
        s.pintarTrabajo();
      });
    };
    const opcion = (ic, titulo, texto, accion, clase = "") => h("div", { class: `salida-opcion${clase ? ` ${clase}` : ""}` },
      h("span", { class: "salida-opcion-icono", "aria-hidden": "true" }, icon(ic)),
      h("div", { class: "salida-opcion-texto" }, h("b", { texto: titulo }), h("span", { class: "tenue", texto })),
      accion);
    const enProyecto = donde.enProyecto || [];
    const opciones = h("div", { class: "salida-opciones", "aria-label": t("csl.output_aria") },
      opcion("proyectos", t("csl.install_project"),
        enProyecto.length ? t("csl.install_already", { list: enProyecto.join(", ") }) : t("csl.install_text"),
        button(t("csl.install_project_btn"), async () => {
          const meta = (await catalogo(true)).find((m) => m.id === id);
          await instalarEnProyecto(id, meta?.titulo || id);
          s.cache.proyectos = null;   // the strip and the output must see the newly installed project
          await s.pintarFranjas();
          s.pintarTrabajo();
        }, { class: "pequeno primario" }), "principal"),
      opcion("subir", donde.enWeb ? t("csl.sync_web") : t("csl.save_web"),
        donde.enWeb ? t("csl.sync_web_text") : t("csl.save_web_text"),
        h("div", { class: "fila" },
          donde.enEquipo || !donde.enWeb ? button(donde.enWeb ? t("csync.push") : t("csl.save_web"), subir, { class: "pequeno", icono: "subir" }) : null,
          donde.enWeb ? button(t("csync.bring"), traer, { class: "pequeno", icono: "descargar" }) : null)),
      opcion("descargar", t("csl.download_zip"), t("csl.download_zip_text"),
        button(t("csl.download_zip_btn"), () => descargarZipSistema(id), { class: "pequeno", icono: "descargar" })),
      opcion("catalogo", t("ce.publish_title"),
        donde.publicado ? t("csl.already_published") : t("csl.publish_text"),
        button(t("ce.publish_btn"), () => {
          clear(s.zonaSalidaDetalle);
          // Only counts as published when the publication really finishes (not when the notice opens).
          publicarEnMercado(id, s.zonaSalidaDetalle, {
            alPublicar: async () => { s.publicadoSesion = true; await s.pintarFranjas(); s.pintarTrabajo(); },
          }).catch((e) => notify(e.message || String(e), "mal"));
        }, { class: "pequeno" })));
    const version = h("div", { class: "fila version-fila" },
      h("span", {}, t("ce.local_version"), h("b", { text: s.abierto?.version?.textContent || "" })),
      h("span", { class: "espacio" }),
      button(t("ce.bump_patch"), () => s.abierto.subirVersion("parche").then(() => s.pintarTrabajo()), { class: "pequeno", titulo: "+ parche" }),
      button(t("ce.bump_minor"), () => s.abierto.subirVersion("menor").then(() => s.pintarTrabajo()), { class: "pequeno", titulo: "+ menor" }),
      button(t("ce.bump_major"), () => s.abierto.subirVersion("mayor").then(() => s.pintarTrabajo()), { class: "pequeno", titulo: "+ mayor" }));
    const avisoNoListo = s.estadoPasos.recomendado !== "entregar"
      ? h("div", { class: "banda aviso" }, t("csl.not_ready", { step: PASO[s.estadoPasos.recomendado].titulo }))
      : null;
    return [
      avisoNoListo,
      s.tarjetaTrabajo(null, opciones, s.zonaSalidaDetalle),
      s.tarjetaTrabajo(t("ce.tab.version"), version,
        h("p", { class: "tenue", text: t("csl.version_hint") })),
    ];
  }
  s.trabajoEntregar = trabajoEntregar;

async function pintarTrabajo({ abrirPrimero = false } = {}) {
    if (!s.abierto || !s.estadoPasos) return;
    const sec = s.abierto.secciones;
    const conEditor = s.pasoActual === "reglas" || s.pasoActual === "piezas" || (s.pasoActual === "proposito" && s.editorVisibleEnProposito);
    const bloques = [];
    if (s.pasoActual === "proposito") {
      bloques.push(s.tarjetaTrabajo(t("ce.tab.basics"), sec.basico,
        s.editorVisibleEnProposito ? null : h("div", { class: "fila" },
          button(t("my_systems.actions.open_editor"), () => s.abrir(s.idAbierto), { class: "pequeno fantasma", icono: "editar" }))));
    }
    if (s.pasoActual === "piezas") {
      bloques.push(h("details", { class: "tarjeta trabajo-bloque piezas-plegable" },
        h("summary", {}, h("b", { text: t("csl.pick_pieces") }), h("span", { class: "tenue", text: t("csl.pick_pieces_suffix") })),
        sec.piezas));
    }
    if (s.pasoActual === "probar") bloques.push(...s.trabajoProbar());
    if (s.pasoActual === "entregar") bloques.push(...(await s.trabajoEntregar()));
    if (conEditor) {
      sec.archivos.hidden = false;
      bloques.push(h("section", { class: "trabajo-editor", "aria-label": t("csl.files_aria") }, sec.archivos));
    }
    for (const nodo of [sec.basico, sec.piezas]) nodo.hidden = false;
    clear(s.zonaTrabajo, ...bloques.filter(Boolean));
    // Entering a step with an editor opens that step's first file (at its first gap).
    if (conEditor && abrirPrimero) {
      const actual = s.abierto.rutaActual?.();
      if (!actual || pasoDeArchivo(actual) !== s.pasoActual) {
        const e = s.estadoPasos.pasos[s.pasoActual];
        const [rel, info] = [...e.archivos.entries()][0]
          || [(s.pasoActual === "reglas" ? ARCHIVOS_REGLAS[0] : s.pasoActual === "proposito" ? ARCHIVOS_PROPOSITO[0] : null), null];
        if (rel) await s.abierto.abrirArchivo(rel, info?.linea ? { linea: info.linea } : undefined).catch(() => {});
      }
    }
  }
  s.pintarTrabajo = pintarTrabajo;

async function pintarFranjas() {
    if (!s.idAbierto || !s.abierto) return;
    s.estadoPasos = await s.datosPasos();
    if (!s.pasoActual) s.pasoActual = s.estadoPasos.recomendado;
    s.pintarCabecera(s.estadoPasos.donde);
    s.pintarRuta();
    s.pintarAhora();
    s.pintarGuia();
  }
  s.pintarFranjas = pintarFranjas;

function pintarCabecera(donde) {
    const meta = (s.cache.cat || []).find((m) => m.id === s.idAbierto) || {};
    const origen = leerOrigen(s.idAbierto);
    const conOrigen = origen.idea || (origen.adjuntos || []).length;
    const cambiar = h("button", { type: "button", class: "boton pequeno", "aria-haspopup": "menu", title: t("csl.open_other") },
      icon("carpeta"), t("nav.systems"), icon("abajo"));
    cambiar.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      const mios = s.cache.mios || await obtener("/api/my-systems").catch(() => ({ sistemas: [] }));
      const otros = (mios.sistemas || []).filter((sis) => sis.local && !sis.archivado && sis.estado !== "papelera" && sis.id !== s.idAbierto)
        .sort((a, b) => (a.titulo || "").localeCompare(b.titulo || "", getLocale())).slice(0, 12);
      menu(cambiar, [
        { text: t("home.new_system"), icono: "mas", action: () => s.abrir("") },
        otros.length ? "-" : null,
        ...otros.map((sis) => ({ text: sis.titulo || sis.id, icono: "editar", action: () => s.abrir(sis.id) })),
        "-",
        { text: t("csl.all_systems"), icono: "lista", action: () => s.abrir("") },
      ].filter(Boolean));
    });
    clear(s.zonaCabecera,
      h("div", { class: "cabecera-sistema-titulo" },
        h("a", { class: "volver-taller tenue", href: "#/creador", text: t("csl.back_to_workshop") }),
        h("h1", { text: meta.titulo || s.idAbierto }),
        h("div", { class: "fila cabecera-sistema-meta" },
          h("code", { class: "tenue", text: s.idAbierto }),
          meta.version ? h("span", { class: "tenue", text: `v${meta.version}` }) : null,
          insigniasDonde(donde),
          conOrigen ? h("button", { type: "button", class: "enlace", text: t("csl.origin_idea"), onclick: s.verOrigen }) : null)),
      h("div", { class: "fila cabecera-sistema-acciones" }, cambiar, s.interruptorAgente));
  }
  s.pintarCabecera = pintarCabecera;

async function verOrigen() {
    const o = leerOrigen(s.idAbierto || "_nuevo");
    await dialog({
      title: t("csl.origin_idea"),
      cancel: t("common.close"),
      content: h("div", { class: "pila" },
        o.idea ? h("div", {}, h("b", { text: t("csl.idea") }), h("p", { text: o.idea })) : h("p", { class: "tenue", text: t("csl.no_idea") }),
        (o.adjuntos || []).length
          ? h("div", {}, h("b", { text: t("ch.attachments_aria") }), h("ul", {}, o.adjuntos.map((n) => h("li", { text: n }))))
          : h("p", { class: "tenue", text: t("csl.no_attachments") })),
      actions: [],
    });
  }
  s.verOrigen = verOrigen;

async function pintarLista() {
    // The SAME list as "Systems" (GET /api/my-systems): local catalog, web drafts, trash and archived.
    await s.catLocal(true);
    const mios = await obtener("/api/my-systems");
    s.cache.mios = mios;
    if (s.idAbierto) return;
    const items = (mios.sistemas || []).map((s) => ({ ...s, instalado: s.instalado || [], errores: s.errores || [] }))
      .sort((a, b) => (a.titulo || "").localeCompare(b.titulo || "", getLocale()));
    const oculto = (m) => m.archivado || m.estado === "papelera";
    let mostrarArchivados = false;
    try { mostrarArchivados = localStorage.getItem(CLAVE_ARCHIVADOS) === "1"; } catch { /* */ }

    const filtro = h("input", { type: "search", placeholder: t("explorer.filter_placeholder"), "aria-label": t("my_systems.view.search_aria") });
    const lista = h("ul", { class: "lista-sistemas-taller" });
    const conArchivados = h("input", { type: "checkbox", checked: mostrarArchivados });
    const cuantosArchivados = items.filter(oculto).length;
    conArchivados.addEventListener("change", () => {
      mostrarArchivados = conArchivados.checked;
      try { localStorage.setItem(CLAVE_ARCHIVADOS, mostrarArchivados ? "1" : "0"); } catch { /* */ }
      pintar();
    });
    const archivar = async (m, si) => {
      await enviar("/api/my-systems/archive", { ids: [m.id], archivar: si });
      await s.pintarLista();
      const deshacer = async () => { await enviar("/api/my-systems/archive", { ids: [m.id], archivar: !si }); await s.pintarLista(); };
      notifyWithAction(si ? t("csl.archived", { name: m.titulo }) : t("csl.unarchived", { name: m.titulo }), t("my_systems.delete.undo"), deshacer);
    };
    const restaurarDePapelera = async (m) => {
      await enviar("/api/my-systems/restore", { entrada: m.entrada });
      s.cache.cat = null;
      notify(t("my_systems.actions.restored", { name: m.titulo }));
      await s.pintarLista();
    };
    const opciones = (m) => [
      { text: m.estado === "web" ? t("my_systems.actions.bring") : t("my_systems.actions.open_editor"), icono: m.estado === "web" ? "descargar" : "editar", action: () => s.abrir(m.id) },
      m.estado === "papelera" ? { text: t("my_systems.actions.restore_menu"), icono: "deshacer", action: () => restaurarDePapelera(m).catch((e) => notify(e.message, "mal")) } : null,
      m.archivado
        ? { text: t("my_systems.actions.back_to_systems"), icono: "deshacer", action: () => archivar(m, false).catch((e) => notify(e.message, "mal")) }
        : { text: m.local ? t("my_systems.actions.archive_hide") : t("csl.forget_systems"), icono: "lista",
          action: () => archivar(m, true).catch((e) => notify(e.message, "mal")) },
      m.local ? "-" : null,
      m.local ? { text: t("my_systems.actions.remove_menu"), icono: "basura", danger: true, action: async () => {
        const hechos = await eliminarSistemas([{ id: m.id, titulo: m.titulo }], {
          instaladoEn: () => m.instalado, web: m.web ? [{ slug: m.id, publicado: m.publicado }] : [],
          alCambiar: async () => { s.cache.cat = null; await s.pintarLista(); },
        }).catch((e) => { notify(e.message, "mal"); return null; });
        return hechos;
      } } : null,
    ];
    const estadoDe = (m) => {
      if (m.estado === "papelera") return badge(t("my_systems.card.in_trash"), "mal");
      if (m.estado === "web") return badge(t("my_systems.card.web_only"), "acento");
      if ((m.errores || []).length) return badge(t("csl.halfway"), "nota");
      if (m.publicado) return badge(t("home.badge.market"), "acento");
      if (m.instalado.length) return badge(t("csl.in_use"), "bien");
      return badge(t("csl.ready_to_deliver"), "bien");
    };
    const pintar = () => {
      const t = filtro.value.trim().toLowerCase();
      const visibles = items.filter((m) => (!t || `${m.titulo} ${m.id}`.toLowerCase().includes(t))
        && (mostrarArchivados || !oculto(m)));
      clear(lista, visibles.map((m) => h("li", { class: "tarjeta-sistema" + (m.archivado ? " archivado" : "") },
        h("a", { href: `#/creador?id=${encodeURIComponent(m.id)}`, class: "tarjeta-sistema-enlace" },
          h("b", { texto: m.titulo || m.id }),
          h("span", { class: "tenue", texto: m.id }),
          h("span", { class: "fila" },
            estadoDe(m),
            m.local && m.web ? badge(t("home.badge.web"), "acento") : null,
            m.archivado ? badge(t("my_systems.card.archived"), "nota") : null),
          h("span", { class: "tarjeta-sistema-seguir", text: m.estado === "web" ? t("csl.bring_continue") : t("csl.continue") })),
        (() => {
          const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono menu-sistema", "aria-haspopup": "menu", title: t("projects.state.options_of", { name: m.titulo }), "aria-label": t("projects.state.options_of", { name: m.titulo }) }, icon("puntos"));
          b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); menu(b, opciones(m)); });
          return b;
        })())));
      if (!visibles.length) {
        lista.append(h("li", { class: "tenue", text: items.length ? (t ? t("csl.no_match") : t("csl.all_archived")) : t("csl.no_systems") }));
      }
    };
    filtro.addEventListener("input", pintar);
    pintar();
    clear(s.zonaLista,
      h("div", { class: "fila separada taller-mis-sistemas-cabecera" },
        h("h2", { text: t("csl.continue_with") }),
        items.length > 4 ? filtro : null),
      lista,
      h("div", { class: "fila separada" },
        cuantosArchivados ? h("label", { class: "fila tenue mostrar-archivados" }, conArchivados, ` ${t("csl.show_archived", { count: cuantosArchivados })}`) : h("span", {}),
        h("a", { class: "tenue enlace-mis-sistemas", href: "#/mis-sistemas", text: t("csl.organize") })));
  }
  s.pintarLista = pintarLista;

async function nuevoConAsistente(modo = "esqueleto") {
    const r = await crearSistema(modo);
    if (!r) return;
    s.cache.cat = null;
    if (typeof r === "string") s.abrir(r);
    else s.abrir(r.id, r.conversacion);
  }
  s.nuevoConAsistente = nuevoConAsistente;
}
