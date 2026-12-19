import { accountActions, accountForms } from "./account.js";
import { t, btn } from "./ui.js";
import { budgets, cashflow, ai, adviceActions, adviceForms } from "./advice.js";
import { planPages, planActions, planForms } from "./plans.js";
import { academy, exercise } from "./academy.js";
import { reports, downloads, reportActions, reportForms } from "./reports.js";
export const pages = { budgets, cashflow, ai, academy, reports, ...planPages },
  actions = {
    ...accountActions,
    ...adviceActions,
    ...planActions,
    ...reportActions,
  },
  forms = {
    ...Object.fromEntries(
      Array.from({ length: 18 }, (_, i) => ["exercise-" + i, exercise]),
    ),
    ...accountForms,
    ...adviceForms,
    ...planForms,
    ...reportForms,
  };
export function extra() {
  return btn("upload", t("Import", "استيراد"), "Upload") + downloads();
}
