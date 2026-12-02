/** mis-sistemas.pintar */
import { obtener, enviar } from "../api.js";
import { h, vaciar, cabecera, boton, insignia, vacio, confirmar, avisar, avisarConAccion, dialogo, icono, menu } from "../ui.js";
import { descargarZipSistema, instalarEnProyecto, FAMILIAS } from "./creador-editor.js";
import { dialogoGithubSistema } from "./github.js";

import * as _pre from "./mis-sistemas.pasos.js";
import { PREFERENCIAS, RAIZ, TODOS, PAPELERA, sinTildes, slugDe, porTitulo, leerPreferencias, guardarPreferencias, botonIcono, eliminarSistemas } from "./mis-sistemas.pasos.js";

export function instalar_pintar(s) {
  const _p = _pre;

async function pintarPapelera(cuerpo) {
    vaciar(cuerpo, h("p", { class: "tenue", texto: "Cargando la papelera…" }));
    const entradas = await obtener("/api/mis-sistemas/papelera");
    if (!entradas.length) {
      vaciar(cuerpo, vacio("La papelera está vacía", "Lo que elimines de «Mis sistemas» llega aquí y se puede restaurar."));
      return;
    }
    const restaurar = async (e) => {
      const r = await enviar("/api/mis-sistemas/restaurar", { entrada: e.entrada });
      await s.recargar();
      avisar(`«${r.titulo}» restaurado${r.carpeta ? ` en «${r.carpeta}»` : ""}`);
    };
    const borrar = async (e) => {
      const ok = await confirmar({ titulo: `¿Borrar para siempre «${e.titulo}»?`, peligro: true, si: "Borrar para siempre",
        texto: `${e.id} ${e.version} se borra de este equipo y no se puede recuperar. No se toca nada del servidor.` });
      if (!ok) return;
      await enviar("/api/mis-sistemas/vaciar", { entrada: e.entrada, confirmar: true });
      await s.recargar();
      avisar("Borrado para siempre");
    };
    const vaciarTodo = async () => {
      const ok = await confirmar({ titulo: "¿Vaciar la papelera?", peligro: true, si: "Vaciar la papelera",
        texto: `Se borran para siempre ${entradas.length} sistema(s) de este equipo. No se toca nada del servidor.` });
      if (!ok) return;
      await enviar("/api/mis-sistemas/vaciar", { confirmar: true });
      await s.recargar();
      avisar("Papelera vacía");
    };
    vaciar(cuerpo, h("div", { class: "fila separada" }, h("p", { class: "tenue", texto: "Restaura un sistema para devolverlo al catálogo (y a su carpeta, si aún existe)." }),
      boton("Vaciar la papelera", vaciarTodo, { clase: "peligro pequeno", icono: "basura" })),
    h("ul", { class: "lista papelera" }, entradas.map((e) => h("li", { class: "fila separada", "data-entrada": e.entrada },
      h("div", {}, h("b", { texto: e.titulo }), " ", h("code", { class: "tenue", texto: `${e.id} ${e.version}` }),
        h("div", { class: "tenue", texto: `Eliminado el ${String(e.eliminado || "").slice(0, 16).replace("T", " a las ")}${e.nombre_carpeta ? ` · estaba en «${e.nombre_carpeta}»` : ""}` }),
        e.choca ? h("div", { class: "aviso-linea", texto: "Ya hay otro sistema con este id: cámbiale el nombre o elimínalo antes de restaurar." }) : null),
      h("div", { class: "fila" }, boton("Restaurar", () => s.restaurar(e), { clase: "primario pequeno", icono: "deshacer" }),
        boton("Borrar para siempre", () => borrar(e), { clase: "fantasma pequeno peligro" }))))));
  }
  s.pintarPapelera = pintarPapelera;

function pintar() {
    s.pintarArbol();
    if (s.actual === PAPELERA) {
      const cuerpo = h("div", { class: "pila" });
      vaciar(s.contenido, h("h2", {}, icono("basura"), " Papelera"), cuerpo);
      s.pintarPapelera(cuerpo).catch((e) => vaciar(cuerpo, h("div", { class: "banda mal", texto: e.message })));
      return;
    }
    const filtrando = Boolean(s.filtros.texto || s.filtros.familia || s.filtros.archivo);
    const enCarpeta = s.actual === RAIZ ? null : s.actual;
    const lista = s.ordenar(s.datos.sistemas.filter((s) => s.pasa(s) && (filtrando || s.actual === TODOS || (s.carpeta || null) === enCarpeta)));
    const manual = s.pref.orden === "manual" && !filtrando && s.actual !== TODOS;
    const titulo = s.actual === TODOS ? "Todos tus sistemas" : s.actual === RAIZ ? "Sin carpeta" : s.ruta(s.actual).join(" / ");
    const subcarpetas = s.actual === TODOS || filtrando ? [] : s.hijas(enCarpeta);
    const migas = s.carpeta(s.actual) ? h("div", { class: "migas tenue" },
      h("button", { type: "button", class: "enlace", texto: "Mis sistemas", onclick: () => s.elegir(TODOS) }),
      s.ancestros(s.actual).map((c, i, todos) => [" / ", i === todos.length - 1 ? h("b", { texto: c.nombre })
        : h("button", { type: "button", class: "enlace", texto: c.nombre, onclick: () => s.elegir(c.id) })])) : null;
    const cuerpo = lista.length || subcarpetas.length ? h("div", { class: "rejilla" },
      subcarpetas.map((c) => {
        const t = h("button", { type: "button", class: "tarjeta carpeta-tarjeta", onclick: () => s.elegir(c.id) },
          icono("carpeta"), h("span", { class: "nodo-nombre", texto: c.nombre }), h("span", { class: "contador", texto: String(s.cuantos(c.id)) }));
        s.soltable(t, s.aceptaEnCarpeta(c.id), s.soltarEnCarpeta(c.id));
        return t;
      }),
      lista.map((s) => s.tarjeta(s, manual)))
      : (s.datos.sistemas.length ? h("div", { class: "soltar-aqui", texto: filtrando ? "Ningún sistema coincide con la búsqueda." : "Carpeta vacía: arrastra sistemas aquí o usa «Mover a…»." })
        : vacio("Aún no tienes sistemas", "Crea tu primer sistema en el Taller y aparecerá aquí.", boton("Ir al Taller", () => s.ir("creador"), { clase: "primario" })));
    if (!lista.length && s.datos.sistemas.length && !filtrando && s.actual !== TODOS) s.soltable(cuerpo, s.aceptaEnCarpeta(enCarpeta), s.soltarEnCarpeta(enCarpeta));
    vaciar(s.contenido, migas, h("div", { class: "fila separada" }, h("h2", { texto: titulo }),
      h("span", { class: "tenue", texto: filtrando ? `${lista.length} de ${s.datos.sistemas.length}` : `${lista.length} sistema(s)` })),
    s.herramientas, s.barraSeleccion, cuerpo,
    manual && lista.length > 1 ? h("p", { class: "tenue pista", texto: "Arrastra un sistema sobre otro para ordenarlos, o sobre una carpeta para moverlo. En el móvil, usa «Mover a…»." }) : null);
    s.pintarSeleccion();
  }
  s.pintar = pintar;
}
