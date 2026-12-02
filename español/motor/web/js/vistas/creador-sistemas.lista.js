/** creador-sistemas.lista */
import { catalogo, obtener, enviar } from "../api.js";
import { h, vaciar, boton, insignia, icono, avisar, avisarConAccion, dialogo, menu } from "../ui.js";
import { eliminarSistemas } from "./mis-sistemas.js";
import { visorBorradorWeb } from "./editor-archivos.js";
import { anotar } from "../registro.js";
import {
  editorSistema, crearSistema,
  descargarZipSistema, instalarEnProyecto, publicarEnMercado,
} from "./creador-editor.js";
import { chatAgente, sincronizarBorrador, panelSugerencias, filtrarPropuestasPendientes } from "./creador.js";
import { inicioConAgente } from "./creador-inicio.js";
import { describirMarcador, leerOrigen, guardarOrigen, moverOrigen, desdePendientes } from "./creador-estado.js";

import * as _pre from "./creador-sistemas.pasos.js";
import { ZONAS, leerZonas, guardarZonas, ROL_ARCHIVO, PASOS, pasoDeArchivo, archivoDeError, resolverPasos } from "./creador-sistemas.pasos.js";

export function instalar_lista(s) {
  const { PASO, ARCHIVOS_PROPOSITO, ARCHIVOS_REGLAS, REGLA_PERMISOS, CLAVE, CLAVE_ARCHIVADOS, guardarZonas, textoEstadoPaso, insigniasDonde, leerZonas, PASOS, ROL_ARCHIVO, ZONAS, pasoDeArchivo, archivoDeError, resolverPasos } = { ..._pre, guardarZonas: _pre.guardarZonas };
  const { } = s;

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
      h("span", { class: "salida-opcion-icono", "aria-hidden": "true" }, icono(ic)),
      h("div", { class: "salida-opcion-texto" }, h("b", { texto: titulo }), h("span", { class: "tenue", texto })),
      accion);
    const enProyecto = donde.enProyecto || [];
    const opciones = h("div", { class: "salida-opciones", "aria-label": "Salida" },
      opcion("proyectos", "Instalar en un proyecto",
        enProyecto.length ? `Ya está en ${enProyecto.join(", ")}. Puedes añadirlo a otros.` : "Tus agentes lo siguen en ese repositorio desde ya.",
        boton("Instalar en proyecto", async () => {
          const meta = (await catalogo(true)).find((m) => m.id === id);
          await instalarEnProyecto(id, meta?.titulo || id);
          s.cache.proyectos = null;   // la franja y la salida tienen que ver el proyecto recién instalado
          await s.pintarFranjas();
          s.pintarTrabajo();
        }, { clase: "pequeno primario" }), "principal"),
      opcion("subir", donde.enWeb ? "Sincronizar con la web" : "Guardar en la web",
        donde.enWeb ? "Sube los cambios de este equipo o trae los de la web." : "Una copia en tu cuenta para seguir desde otro equipo o con uxyn en la web.",
        h("div", { class: "fila" },
          donde.enEquipo || !donde.enWeb ? boton(donde.enWeb ? "Subir" : "Guardar en la web", subir, { clase: "pequeno", icono: "subir" }) : null,
          donde.enWeb ? boton("Traer", traer, { clase: "pequeno", icono: "descargar" }) : null)),
      opcion("descargar", "Descargar .zip", "Todos los archivos del sistema en un zip, para compartirlo o guardarlo.",
        boton("Descargar .zip", () => descargarZipSistema(id), { clase: "pequeno", icono: "descargar" })),
      opcion("catalogo", "Publicar en el Mercado",
        donde.publicado ? "Ya hay una versión publicada. Sube la versión antes de publicar otra." : "Una versión fija que cualquiera puede instalar.",
        boton("Publicar", () => {
          vaciar(s.zonaSalidaDetalle);
          // Solo cuenta como publicado cuando la publicación termina de verdad (no al abrir el aviso).
          publicarEnMercado(id, s.zonaSalidaDetalle, {
            alPublicar: async () => { publicadoSesion = true; await s.pintarFranjas(); s.pintarTrabajo(); },
          }).catch((e) => avisar(e.message || String(e), "mal"));
        }, { clase: "pequeno" })));
    const version = h("div", { class: "fila version-fila" },
      h("span", {}, "Versión ", h("b", { texto: s.abierto?.version?.textContent || "" })),
      h("span", { class: "espacio" }),
      boton("Arreglo pequeño", () => s.abierto.subirVersion("parche").then(() => s.pintarTrabajo()), { clase: "pequeno", titulo: "+ parche" }),
      boton("Mejora", () => s.abierto.subirVersion("menor").then(() => s.pintarTrabajo()), { clase: "pequeno", titulo: "+ menor" }),
      boton("Cambio grande", () => s.abierto.subirVersion("mayor").then(() => s.pintarTrabajo()), { clase: "pequeno", titulo: "+ mayor" }));
    const avisoNoListo = s.estadoPasos.recomendado !== "entregar"
      ? h("div", { class: "banda aviso" }, `Aún le falta algo (${PASO[s.estadoPasos.recomendado].titulo}). Puedes descargarlo o guardarlo, pero instálalo o publícalo cuando esté listo.`)
      : null;
    return [
      avisoNoListo,
      s.tarjetaTrabajo(null, opciones, s.zonaSalidaDetalle),
      s.tarjetaTrabajo("Versión", version,
        h("p", { class: "tenue", texto: "Sube la versión al terminar una mejora: los proyectos donde está instalado podrán actualizarse." })),
    ];
  }
  s.trabajoEntregar = trabajoEntregar;

async function pintarTrabajo({ abrirPrimero = false } = {}) {
    if (!s.abierto || !s.estadoPasos) return;
    const s = s.abierto.secciones;
    const conEditor = s.pasoActual === "reglas" || s.pasoActual === "piezas" || (s.pasoActual === "proposito" && s.editorVisibleEnProposito);
    const bloques = [];
    if (s.pasoActual === "proposito") {
      bloques.push(s.tarjetaTrabajo("Lo básico", s.basico,
        s.editorVisibleEnProposito ? null : h("div", { class: "fila" },
          boton("Editar los archivos a mano", () => { editorVisibleEnProposito = true; s.pintarTrabajo({ abrirPrimero: true }); }, { clase: "pequeno fantasma", icono: "editar" }))));
    }
    if (s.pasoActual === "piezas") {
      bloques.push(h("details", { class: "tarjeta trabajo-bloque piezas-plegable" },
        h("summary", {}, h("b", { texto: "Elegir piezas" }), h("span", { class: "tenue", texto: " · activa solo las partes que necesita tu sistema" })),
        s.piezas));
    }
    if (s.pasoActual === "probar") bloques.push(...s.trabajoProbar());
    if (s.pasoActual === "entregar") bloques.push(...(await s.trabajoEntregar()));
    if (conEditor) {
      s.archivos.hidden = false;
      bloques.push(h("section", { class: "trabajo-editor", "aria-label": "Archivos del sistema" }, s.archivos));
    }
    for (const nodo of [s.basico, s.piezas]) nodo.hidden = false;
    vaciar(s.zonaTrabajo, ...bloques.filter(Boolean));
    // Al entrar en un paso con editor, se abre el primer archivo de ese paso (en su primer hueco).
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
    estadoPasos = await s.datosPasos();
    if (!s.pasoActual) pasoActual = s.estadoPasos.recomendado;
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
    const cambiar = h("button", { type: "button", class: "boton pequeno", "aria-haspopup": "menu", title: "Abrir otro sistema" },
      icono("carpeta"), "Sistemas", icono("abajo"));
    cambiar.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      const mios = s.cache.mios || await obtener("/api/mis-sistemas").catch(() => ({ sistemas: [] }));
      const otros = (mios.sistemas || []).filter((sis) => sis.local && !sis.archivado && sis.estado !== "papelera" && sis.id !== s.idAbierto)
        .sort((a, b) => (a.titulo || "").localeCompare(b.titulo || "", "es")).slice(0, 12);
      menu(cambiar, [
        { texto: "Nuevo sistema", icono: "mas", accion: () => s.abrir("") },
        otros.length ? "-" : null,
        ...otros.map((sis) => ({ texto: sis.titulo || sis.id, icono: "editar", accion: () => s.abrir(sis.id) })),
        "-",
        { texto: "Todos mis sistemas", icono: "lista", accion: () => s.abrir("") },
      ].filter(Boolean));
    });
    vaciar(s.zonaCabecera,
      h("div", { class: "cabecera-sistema-titulo" },
        h("a", { class: "volver-taller tenue", href: "#/creador", texto: "← Taller" }),
        h("h1", { texto: meta.titulo || s.idAbierto }),
        h("div", { class: "fila cabecera-sistema-meta" },
          h("code", { class: "tenue", texto: s.idAbierto }),
          meta.version ? h("span", { class: "tenue", texto: `v${meta.version}` }) : null,
          insigniasDonde(donde),
          conOrigen ? h("button", { type: "button", class: "enlace", texto: "Idea de origen", onclick: s.verOrigen }) : null)),
      h("div", { class: "fila cabecera-sistema-acciones" }, cambiar, s.interruptorAgente));
  }
  s.pintarCabecera = pintarCabecera;

async function verOrigen() {
    const o = leerOrigen(s.idAbierto || "_nuevo");
    await dialogo({
      titulo: "Idea de origen",
      cancelar: "Cerrar",
      contenido: h("div", { class: "pila" },
        o.idea ? h("div", {}, h("b", { texto: "Idea" }), h("p", { texto: o.idea })) : h("p", { class: "tenue", texto: "Sin idea guardada." }),
        (o.adjuntos || []).length
          ? h("div", {}, h("b", { texto: "Adjuntos" }), h("ul", {}, o.adjuntos.map((n) => h("li", { texto: n }))))
          : h("p", { class: "tenue", texto: "Sin adjuntos." })),
      acciones: [],
    });
  }
  s.verOrigen = verOrigen;

async function pintarLista() {
    // La MISMA lista que «Mis sistemas» (GET /api/mis-sistemas): catálogo local, borradores web, papelera y archivados.
    await s.catLocal(true);
    const mios = await obtener("/api/mis-sistemas");
    s.cache.mios = mios;
    if (s.idAbierto) return;
    const items = (mios.sistemas || []).map((s) => ({ ...s, instalado: s.instalado || [], errores: s.errores || [] }))
      .sort((a, b) => (a.titulo || "").localeCompare(b.titulo || "", "es"));
    const oculto = (m) => m.archivado || m.estado === "papelera";
    let mostrarArchivados = false;
    try { mostrarArchivados = localStorage.getItem(CLAVE_ARCHIVADOS) === "1"; } catch { /* */ }

    const filtro = h("input", { type: "search", placeholder: "Buscar…", "aria-label": "Buscar sistema" });
    const lista = h("ul", { class: "lista-sistemas-taller" });
    const conArchivados = h("input", { type: "checkbox", checked: mostrarArchivados });
    const cuantosArchivados = items.filter(oculto).length;
    conArchivados.addEventListener("change", () => {
      mostrarArchivados = conArchivados.checked;
      try { localStorage.setItem(CLAVE_ARCHIVADOS, mostrarArchivados ? "1" : "0"); } catch { /* */ }
      pintar();
    });
    const archivar = async (m, si) => {
      await enviar("/api/mis-sistemas/archivar", { ids: [m.id], archivar: si });
      await s.pintarLista();
      const deshacer = async () => { await enviar("/api/mis-sistemas/archivar", { ids: [m.id], archivar: !si }); await s.pintarLista(); };
      avisarConAccion(si ? `«${m.titulo}» archivado: ya no sale en el Taller (no se borró nada)` : `«${m.titulo}» de vuelta en el Taller`, "Deshacer", deshacer);
    };
    const restaurarDePapelera = async (m) => {
      await enviar("/api/mis-sistemas/restaurar", { entrada: m.entrada });
      s.cache.cat = null;
      avisar(`«${m.titulo}» restaurado de la papelera`);
      await s.pintarLista();
    };
    const opciones = (m) => [
      { texto: m.estado === "web" ? "Abrir (traer para editar)" : "Abrir", icono: "editar", accion: () => s.abrir(m.id) },
      m.estado === "papelera" ? { texto: "Restaurar de la papelera", icono: "deshacer", accion: () => restaurarDePapelera(m).catch((e) => avisar(e.message, "mal")) } : null,
      m.archivado
        ? { texto: "Volver al Taller", icono: "deshacer", accion: () => archivar(m, false).catch((e) => avisar(e.message, "mal")) }
        : { texto: m.local ? "Archivar (ocultar del Taller)" : "Olvidar en el Taller (solo aquí)", icono: "lista",
          accion: () => archivar(m, true).catch((e) => avisar(e.message, "mal")) },
      m.local ? "-" : null,
      m.local ? { texto: "Eliminar…", icono: "basura", peligro: true, accion: async () => {
        const hechos = await eliminarSistemas([{ id: m.id, titulo: m.titulo }], {
          instaladoEn: () => m.instalado, web: m.web ? [{ slug: m.id, publicado: m.publicado }] : [],
          alCambiar: async () => { s.cache.cat = null; await s.pintarLista(); },
        }).catch((e) => { avisar(e.message, "mal"); return null; });
        return hechos;
      } } : null,
    ];
    const estadoDe = (m) => {
      if (m.estado === "papelera") return insignia("en la papelera", "mal");
      if (m.estado === "web") return insignia("solo en la web", "acento");
      if ((m.errores || []).length) return insignia("a medias", "nota");
      if (m.publicado) return insignia("en el Mercado", "acento");
      if (m.instalado.length) return insignia("en uso", "bien");
      return insignia("listo para entregar", "bien");
    };
    const pintar = () => {
      const t = filtro.value.trim().toLowerCase();
      const visibles = items.filter((m) => (!t || `${m.titulo} ${m.id}`.toLowerCase().includes(t))
        && (mostrarArchivados || !oculto(m)));
      vaciar(lista, visibles.map((m) => h("li", { class: "tarjeta-sistema" + (m.archivado ? " archivado" : "") },
        h("a", { href: `#/creador?id=${encodeURIComponent(m.id)}`, class: "tarjeta-sistema-enlace" },
          h("b", { texto: m.titulo || m.id }),
          h("span", { class: "tenue", texto: m.id }),
          h("span", { class: "fila" },
            estadoDe(m),
            m.local && m.web ? insignia("web", "acento") : null,
            m.archivado ? insignia("archivado", "nota") : null),
          h("span", { class: "tarjeta-sistema-seguir", texto: m.estado === "web" ? "Traer y seguir →" : "Seguir →" })),
        (() => {
          const b = h("button", { type: "button", class: "boton fantasma pequeno solo-icono menu-sistema", "aria-haspopup": "menu", title: `Opciones de ${m.titulo}`, "aria-label": `Opciones de ${m.titulo}` }, icono("puntos"));
          b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); menu(b, opciones(m)); });
          return b;
        })())));
      if (!visibles.length) {
        lista.append(h("li", { class: "tenue", texto: items.length ? (t ? "Nada coincide." : "Todos tus sistemas están archivados o en la papelera.") : "Aún no tienes sistemas: empieza arriba." }));
      }
    };
    filtro.addEventListener("input", pintar);
    pintar();
    vaciar(s.zonaLista,
      h("div", { class: "fila separada taller-mis-sistemas-cabecera" },
        h("h2", { texto: "Continúa con un sistema" }),
        items.length > 4 ? filtro : null),
      lista,
      h("div", { class: "fila separada" },
        cuantosArchivados ? h("label", { class: "fila tenue mostrar-archivados" }, conArchivados, ` Mostrar archivados y papelera (${cuantosArchivados})`) : h("span", {}),
        h("a", { class: "tenue enlace-mis-sistemas", href: "#/mis-sistemas", texto: "Organizar en Mis sistemas →" })));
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
