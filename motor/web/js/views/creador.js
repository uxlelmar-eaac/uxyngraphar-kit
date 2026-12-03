// Creador local (ADR 0013): chat de uxyn en «Creador de sistemas» y sincronización con borradores web.
// Nada se escribe sin que la persona lo acepte. Las sugerencias viven en «Por revisar», no perdidas en el chat.

export {
  diferenciasLineas,
  vistaDiferencias,
  selectorIA,
  filtrarPropuestasPendientes,
} from "./creador.ia.js";

export {
  decidirTodas,
  panelSugerencias,
} from "./creador.sugerencias.js";

export { chatAgente } from "./creador.chat.js";

export {
  sincronizarBorrador,
  tarjetaCreador,
} from "./creador.sync.js";
