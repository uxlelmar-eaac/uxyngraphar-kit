// Diálogos de carpetas y movimiento en Mis sistemas.

import { enviar } from "../api.js";
import { h, avisar, dialogo, confirmar } from "../ui.js";

export function crearDialogosMisSistemas(ctx) {
  const {
    datos, recargar, cambiar, mover, moverCarpeta,
    carpeta, hijas, descendientes, nombreCarpeta,
  } = ctx;

  function opcionesDestino(seleccionado, excluir = new Set()) {
    const opciones = [h("option", { value: "", texto: "Sin carpeta (raíz)", selected: !seleccionado })];
    const recorrer = (padre, nivel) => {
      for (const c of hijas(padre)) {
        if (excluir.has(c.id)) continue;
        opciones.push(h("option", { value: c.id, selected: c.id === seleccionado, texto: `${"\u00a0\u00a0".repeat(nivel)}${c.nombre}` }));
        recorrer(c.id, nivel + 1);
      }
    };
    recorrer(null, 1);
    return opciones;
  }

  async function nuevaCarpeta(padre = null) {
    const nombre = h("input", { type: "text", maxlength: "40", placeholder: "Por ejemplo: Pruebas, Clientes, Archivados", "aria-label": "Nombre de la carpeta" });
    const dentro = h("select", { "aria-label": "Dentro de" }, opcionesDestino(padre));
    const id = await dialogo({ titulo: "Nueva carpeta", contenido: h("div", { class: "pila" },
      h("p", { class: "tenue", texto: "Las carpetas solo ordenan esta vista: no mueven nada en tu disco ni cambian ningún sistema." }),
      h("label", { class: "campo" }, "Nombre", nombre), h("label", { class: "campo" }, "Dentro de", dentro)),
      acciones: [{ texto: "Crear carpeta", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        const org = await enviar("/api/mis-sistemas/carpeta", { accion: "crear", nombre: nombre.value, padre: dentro.value || null });
        const nueva = org.carpetas.find((c) => (c.padre || null) === (dentro.value || null) && c.nombre.toLowerCase() === nombre.value.trim().replace(/\s+/g, " ").toLowerCase());
        return nueva?.id || true;
      } }] });
    if (id) { await recargar(); avisar("Carpeta creada"); }
    return id;
  }

  async function renombrarCarpeta(c) {
    const nombre = h("input", { type: "text", maxlength: "40", value: c.nombre, "aria-label": "Nombre de la carpeta" });
    const ok = await dialogo({ titulo: `Cambiar el nombre de «${c.nombre}»`, contenido: h("label", { class: "campo" }, "Nombre", nombre),
      acciones: [{ texto: "Guardar", clase: "primario", accion: async () => {
        if (!nombre.value.trim()) { avisar("Escribe un nombre para la carpeta", "mal"); return false; }
        await enviar("/api/mis-sistemas/carpeta", { accion: "renombrar", id: c.id, nombre: nombre.value });
        return true;
      } }] });
    if (ok) await recargar();
  }

  async function moverCarpetaDialogo(c) {
    const dentro = h("select", { "aria-label": "Mover dentro de" }, opcionesDestino(c.padre, new Set([c.id, ...descendientes(c.id)])));
    const destino = await dialogo({ titulo: `Mover la carpeta «${c.nombre}»`, contenido: h("label", { class: "campo" }, "Dentro de", dentro),
      acciones: [{ texto: "Mover", clase: "primario", accion: () => ({ padre: dentro.value || null }) }] });
    if (destino) await moverCarpeta(c.id, destino.padre);
  }

  async function borrarCarpeta(c) {
    const subcarpetas = descendientes(c.id);
    const todas = new Set([c.id, ...subcarpetas]);
    const dentro = datos.sistemas.filter((s) => todas.has(s.carpeta));
    if (dentro.length || subcarpetas.size) {
      const ok = await confirmar({ titulo: `¿Borrar la carpeta «${c.nombre}»?`, peligro: true, si: "Borrar la carpeta",
        texto: `Tiene ${dentro.length} sistema(s)${subcarpetas.size ? ` y ${subcarpetas.size} subcarpeta(s)` : ""}. Los sistemas pasan a «Sin carpeta»: no se borra ninguno.` });
      if (!ok) return;
    }
    await cambiar("/api/mis-sistemas/carpeta", { accion: "borrar", id: c.id, confirmar: true }, `Carpeta «${c.nombre}» borrada`);
  }

  async function moverDialogo(ids) {
    const una = ids.length === 1 ? datos.sistemas.find((s) => s.id === ids[0]) : null;
    const dentro = h("select", { "aria-label": "Mover a" }, opcionesDestino(una?.carpeta || null));
    const nueva = h("input", { type: "text", maxlength: "40", placeholder: "Nombre de la carpeta nueva (opcional)", "aria-label": "O crea una carpeta nueva" });
    const destino = await dialogo({ titulo: una ? `Mover «${una.titulo}»` : `Mover ${ids.length} sistemas`,
      contenido: h("div", { class: "pila" }, h("label", { class: "campo" }, "Carpeta", dentro),
        h("label", { class: "campo" }, "O crea una carpeta nueva (dentro de la elegida)", nueva)),
      acciones: [{ texto: "Mover", clase: "primario", accion: async () => {
        if (!nueva.value.trim()) return { carpeta: dentro.value || null };
        const org = await enviar("/api/mis-sistemas/carpeta", { accion: "crear", nombre: nueva.value, padre: dentro.value || null });
        const nombre = nueva.value.trim().replace(/\s+/g, " ").toLowerCase();
        return { carpeta: org.carpetas.find((c) => (c.padre || null) === (dentro.value || null) && c.nombre.toLowerCase() === nombre)?.id || null };
      } }] });
    if (destino) await mover(ids, destino.carpeta);
  }

  return { nuevaCarpeta, renombrarCarpeta, moverCarpetaDialogo, borrarCarpeta, moverDialogo, opcionesDestino };
}