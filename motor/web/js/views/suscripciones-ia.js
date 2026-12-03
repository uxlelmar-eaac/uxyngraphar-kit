// Suscripciones de IA (CLI en el equipo + claves en la web). Vive en Cuenta; salió de Agentes (1.7.2 workspace).

import { obtener, enviar } from "../api.js";
import { h, vaciar, boton, insignia, avisar, dialogo } from "../ui.js";

function abrirUrl(url) {
  if (url) window.open(url, "_blank", "noopener,noreferrer");
}

async function iniciarSesionCli(s) {
  let estado;
  try {
    estado = await enviar("/api/ia/suscripciones/iniciar", { proveedor: s.proveedor });
  } catch (e) {
    avisar(e?.message || `No se pudo iniciar sesión en ${s.nombre}`, "mal");
    return;
  }
  const contenedor = h("div", { class: "pila" });
  let vivo = true;
  let temporizador = null;

  function pintar(est) {
    const nodos = [];
    if (est.estado === "listo") {
      nodos.push(h("div", { class: "banda acento", style: "display:block" },
        h("strong", { texto: "Sesión iniciada. " }), `Ya puedes usar ${s.nombre} donde el kit lo ofrezca.`));
    } else if (est.estado === "error") {
      nodos.push(h("div", { class: "banda aviso", style: "display:block" },
        h("strong", { texto: "No se completó el inicio de sesión: " }),
        est.error || `prueba a ejecutar «${s.iniciar_sesion}» en una terminal.`));
    } else {
      nodos.push(h("p", { class: "tenue", texto: est.url
        ? "Se abrió la página del proveedor en tu navegador. Completa el inicio de sesión allí y vuelve aquí."
        : `Esperando enlace de inicio de sesión de ${s.nombre}…` }));
    }
    if (est.codigo) {
      nodos.push(h("div", { class: "banda acento fila separada" },
        h("span", {}, "Código: ", h("strong", { style: "font-size:1.15em;letter-spacing:0.08em", texto: est.codigo })),
        boton("Copiar código", async () => { await navigator.clipboard.writeText(est.codigo); avisar("Código copiado"); }, { clase: "pequeno" })));
    }
    if (est.url) {
      nodos.push(h("div", { class: "acciones" },
        boton("Abrir página de inicio de sesión", () => abrirUrl(est.url), { clase: "primario pequeno" }),
        boton("Copiar enlace", async () => { await navigator.clipboard.writeText(est.url); avisar("Enlace copiado"); }, { clase: "pequeno" })));
    }
    if (est.salida?.length) {
      nodos.push(h("pre", { class: "informe", texto: est.salida.join("\n") }));
    }
    vaciar(contenedor, nodos);
  }

  pintar(estado);
  if (estado.estado === "listo") avisar(`${s.nombre}: sesión iniciada`, "bien");

  const sondear = async () => {
    if (!vivo || estado.estado !== "en_curso") return;
    try {
      estado = await obtener(`/api/ia/suscripciones/estado?id=${encodeURIComponent(estado.id)}`);
      if (!vivo) return;
      pintar(estado);
      if (estado.estado === "listo") {
        avisar(`${s.nombre}: sesión iniciada`, "bien");
        return;
      }
      if (estado.estado === "en_curso") temporizador = setTimeout(sondear, 1200);
    } catch {
      if (vivo) temporizador = setTimeout(sondear, 2000);
    }
  };
  if (estado.estado === "en_curso") temporizador = setTimeout(sondear, 1000);

  await dialogo({
    titulo: `Iniciar sesión en ${s.nombre}`,
    contenido: contenedor,
    cancelar: "Cerrar",
    acciones: s.url_claves ? [{ texto: "Abrir página de claves", clase: "pequeno", accion: () => { abrirUrl(s.url_claves); return false; } }] : [],
  });
  vivo = false;
  if (temporizador) clearTimeout(temporizador);
  if (estado.estado === "en_curso") {
    enviar("/api/ia/suscripciones/cancelar", { id: estado.id }).catch(() => {});
  }
}

/** Bloque completo de suscripciones (CLI + web). Null si la API no responde. */
export async function seccionSuscripciones() {
  const subs = await obtener("/api/ia/suscripciones").catch(() => null);
  if (!subs) return null;

  const tarjetaSuscripcion = (s) => h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("h3", { texto: s.nombre }),
      h("div", { class: "fila" },
        insignia(`riesgo ${s.riesgo}`, s.riesgo === "bajo" ? "bien" : "nota"),
        s.instalada ? insignia("en este equipo", "bien") : insignia("no instalada"))),
    h("p", { class: "tenue", texto: s.planes }),
    h("div", { class: s.riesgo === "bajo" ? "banda acento" : "banda aviso", style: "display:block" },
      h("strong", { texto: s.riesgo === "bajo" ? "Cómo funciona: " : "Antes de usar tu suscripción: " }), s.aviso),
    h("p", { class: "tenue", texto: `Comando de sesión: ${s.iniciar_sesion}` }),
    h("div", { class: "acciones" },
      s.instalada
        ? boton("Iniciar sesión", () => iniciarSesionCli(s), { clase: "primario pequeno" })
        : (s.url_instalar ? boton("Instalar CLI", () => abrirUrl(s.url_instalar), { clase: "primario pequeno" }) : null),
      s.url_claves ? boton("Abrir clave en la web", () => abrirUrl(s.url_claves), { clase: "pequeno" }) : null,
      boton("Copiar comando", async () => { await navigator.clipboard.writeText(s.iniciar_sesion.split("  ")[0]); avisar("Copiado"); }, { clase: "pequeno fantasma" })));

  const tarjetaWeb = (w) => h("div", { class: "tarjeta tarjeta-item" },
    h("div", { class: "fila separada" }, h("h3", { texto: w.nombre }),
      insignia(`riesgo ${w.riesgo}`, w.riesgo === "bajo" ? "bien" : "nota")),
    h("p", { class: "tenue", texto: w.planes }),
    h("div", { class: w.riesgo === "bajo" ? "banda acento" : "banda aviso", style: "display:block" },
      h("strong", { texto: "Cómo funciona: " }), w.aviso),
    h("div", { class: "acciones" },
      boton("Abrir clave en la web", () => abrirUrl(w.url_claves), { clase: "primario pequeno" }),
      subs.url_cuenta_ia ? boton("Pegar en mi cuenta", () => abrirUrl(subs.url_cuenta_ia), { clase: "pequeno" }) : null));

  return h("div", { class: "pila seccion" },
    h("h2", { texto: "Tus suscripciones de IA" }),
    h("p", { class: "tenue", texto: "CLI en este equipo o clave en la cuenta web. Los agentes locales se conectan en Agentes." }),
    h("div", { class: "rejilla" }, subs.disponibles.map(tarjetaSuscripcion)),
    subs.web?.length ? h("h3", { texto: "Planes y suscripciones por clave en la web" }) : null,
    subs.web?.length ? h("div", { class: "rejilla" }, subs.web.map(tarjetaWeb)) : null,
    ...(subs.no_permitidas || []).map((n) => h("div", { class: "banda aviso", style: "display:block" },
      h("strong", { texto: `${n.nombre}: no disponible. ` }), n.motivo)),
    h("p", { class: "tenue", texto: `Términos revisados el ${subs.revisado}.` }));
}
