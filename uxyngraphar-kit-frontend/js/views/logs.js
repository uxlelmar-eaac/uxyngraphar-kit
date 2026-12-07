// Compat: #/logs redirects to Account -> Logs (ADR 0015).

import { h } from "../ui.js";
import { t } from "../i18n/index.js";

export async function vista(_params, { ir: go }) {
  go("cuenta", { pestana: "logs" });
  return h("p", { class: "tenue", text: t("logs.redirect") });
}
