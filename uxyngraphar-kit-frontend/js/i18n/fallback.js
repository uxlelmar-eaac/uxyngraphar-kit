// Minimal embedded fallback strings for offline / pre-bootstrap error states.
export const FALLBACK_STRINGS = {
  es: {
    "common.error.generic": "Algo salió mal.",
    "common.error.no_connection": "No hay conexión con el panel.",
    "app.expired_link": "Este enlace ya se usó o caducó. Abre el panel con el comando uxyngraphar o con su acceso directo.",
    "app.disconnect.closed.title": "El panel se cerró",
    "app.disconnect.closed.text": "Para volver a abrirlo, usa el acceso directo de uxyngraphar o escribe «uxyngraphar panel» en una terminal.",
    "app.disconnect.down.title": "Se perdió la conexión con el panel",
    "app.disconnect.down.text": "El panel se cerró o se está reiniciando. Si vuelve en el mismo puerto, esta pestaña se reconecta sola.",
    "app.disconnect.no_session.title": "El panel se reinició: esta pestaña quedó con un permiso viejo",
    "app.disconnect.no_session.text": "Abre el panel con el acceso directo o «uxyngraphar panel»: en cuanto lo hagas, esta pestaña también se reconecta sola.",
  },
  en: {
    "common.error.generic": "Something went wrong.",
    "common.error.no_connection": "No connection to the panel.",
    "app.expired_link": "This link was already used or expired. Open the panel with the uxyngraphar command or its shortcut.",
    "app.disconnect.closed.title": "Panel closed",
    "app.disconnect.closed.text": "To reopen it, use the uxyngraphar shortcut or run «uxyngraphar panel» in a terminal.",
    "app.disconnect.down.title": "Lost connection to the panel",
    "app.disconnect.down.text": "The panel closed or is restarting. If it returns on the same port, this tab will reconnect automatically.",
    "app.disconnect.no_session.title": "Panel restarted: this tab has an expired session",
    "app.disconnect.no_session.text": "Open the panel with the shortcut or «uxyngraphar panel»: once you do, this tab will reconnect automatically.",
  },
};
