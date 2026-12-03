// Vista de la papelera de sistemas.

import { obtener, enviar } from "../api.js";
import { h, vaciar, vacio, boton, confirmar, avisar } from "../ui.js";

export async function pintarPapelera(cuerpo, recargar) {
  vaciar(cuerpo, h("p", { class: "tenue", texto: "Cargando la papelera…" }));
  const entradas = await obtener("/api/mis-sistemas/papelera");
  if (!entradas.length) {
    vaciar(cuerpo, vacio("La papelera está vacía", "Lo que elimines de «Sistemas» llega aquí y se puede restaurar."));
    return;
  }
  const restaurar = async (e) => {
    const r = await enviar("/api/mis-sistemas/restaurar", { entrada: e.entrada });
    await recargar();
    avisar(`«${r.titulo}» restaurado${r.carpeta ? ` en «${r.carpeta}»` : ""}`);
  };
  const borrar = async (e) => {
    const ok = await confirmar({ titulo: `¿Borrar para siempre «${e.titulo}»?`, peligro: true, si: "Borrar para siempre",
      texto: `${e.id} ${e.version} se borra de este equipo y no se puede recuperar. No se toca nada del servidor.` });
    if (!ok) return;
    await enviar("/api/mis-sistemas/vaciar", { entrada: e.entrada, confirmar: true });
    await recargar();
    avisar("Borrado para siempre");
  };
  const vaciarTodo = async () => {
    const ok = await confirmar({ titulo: "¿Vaciar la papelera?", peligro: true, si: "Vaciar la papelera",
      texto: `Se borran para siempre ${entradas.length} sistema(s) de este equipo. No se toca nada del servidor.` });
    if (!ok) return;
    await enviar("/api/mis-sistemas/vaciar", { confirmar: true });
    await recargar();
    avisar("Papelera vacía");
  };
  vaciar(cuerpo, h("div", { class: "fila separada" }, h("p", { class: "tenue", texto: "Restaura un sistema para devolverlo al catálogo (y a su carpeta, si aún existe)." }),
    boton("Vaciar la papelera", vaciarTodo, { clase: "peligro pequeno", icono: "basura" })),
  h("ul", { class: "lista papelera" }, entradas.map((e) => h("li", { class: "fila separada", "data-entrada": e.entrada },
    h("div", {}, h("b", { texto: e.titulo }), " ", h("code", { class: "tenue", texto: `${e.id} ${e.version}` }),
      h("div", { class: "tenue", texto: `Eliminado el ${String(e.eliminado || "").slice(0, 16).replace("T", " a las ")}${e.nombre_carpeta ? ` · estaba en «${e.nombre_carpeta}»` : ""}` }),
      e.choca ? h("div", { class: "aviso-linea", texto: "Ya hay otro sistema con este id: cámbiale el nombre o elimínalo antes de restaurar." }) : null),
    h("div", { class: "fila" }, boton("Restaurar", () => restaurar(e), { clase: "primario pequeno", icono: "deshacer" }),
      boton("Borrar para siempre", () => borrar(e), { clase: "fantasma pequeno peligro" }))))));
}