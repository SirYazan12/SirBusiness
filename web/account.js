import {
  $,
  p,
  t,
  state as s,
  biz,
  names,
  n,
  btn,
  esc,
  field,
  select,
  num,
  submit,
  api,
  modal,
  save,
  close,
  toast,
} from "./ui.js";
Object.assign(names, {
  viewer: ["Viewer", "مشاهد"],
  editor: ["Editor", "محرر"],
  remove: ["Revoke", "إلغاء الصلاحية"],
  ownerRole: ["Owner", "مالك"],
  none: ["No test plan", "دون خطة اختبار"],
  pro: ["Test Pro", "احترافي تجريبي"],
  business: ["Test Business", "أعمال تجريبية"],
  suspend: ["Suspend", "إيقاف"],
  enable: ["Enable", "تفعيل"],
  aiEnabled: ["Enabled local AI", "تفعيل الذكاء المحلي"],
  aiDisabled: ["Disabled local AI", "تعطيل الذكاء المحلي"],
  bootstrap: ["Administrator setup", "إعداد المسؤول"],
});
const title = () => t("Local test account", "حساب اختبار محلي");
const alias = () =>
  field(
    "alias",
    t(
      "Fictional alias (3–28 Latin letters, numbers or _)",
      "اسم تجريبي (٣ إلى ٢٨ حرفاً لاتينياً أو أرقاماً أو _)",
    ),
    "",
    "text",
    'required pattern="[A-Za-z0-9_]{3,28}" autocomplete="username"',
  );
const password = () =>
  field(
    "password",
    t(
      "Test passphrase (12+ characters)",
      "عبارة مرور تجريبية (١٢ حرفاً على الأقل)",
    ),
    "",
    "password",
    'minlength="12" maxlength="128" required autocomplete="off"',
  );
const refresh = (b = 1) => {
  p.b = b;
  save();
  location.reload();
};
function credentials(kind) {
  const login = kind === "login";
  modal(
    title(),
    `<form id="credentials" data-kind="${kind}"><p>${t("Fictional credentials and data only. No email, payments or external services. Use a unique test passphrase.", "استخدم اسماً وبيانات افتراضية وعبارة اختبار فريدة فقط. دون بريد أو مدفوعات أو خدمات خارجية.")}</p>${alias()}${password()}${submit(login ? t("Sign in", "دخول") : t("Create test account", "إنشاء حساب اختبار"))}${btn("credentials:" + (login ? "register" : "login"), login ? t("Create test account", "إنشاء حساب اختبار") : t("Sign in", "دخول"), "", "link")}</form>`,
  );
}
export function accountStatus() {
  const a = s.account;
  if (!a) return "";
  const text =
    a.tier !== "none"
      ? n(a.tier)
      : a.remaining == null
        ? t("Trial not started", "لم تبدأ التجربة")
        : a.remaining <= 0
          ? t("Trial expired · Read only", "انتهت التجربة · قراءة فقط")
          : t("Trial hours remaining", "الساعات المتبقية للتجربة") +
            " · " +
            num(Math.ceil(a.remaining / 3600));
  return btn(
    "account",
    esc(a.alias) + " · " + text,
    a.warning ? "Bell" : "CircleUserRound",
    "soft",
  );
}
function account() {
  const a = s.account;
  if (!a) return credentials("login");
  const owned = s.businesses.filter((b) => b.role === "owner");
  let html =
    accountStatus() +
    `<p>${t("Sandbox only. No card, charges or automatic renewal. Shared demos remain free.", "بيئة اختبار فقط. لا تتطلب بطاقة ولا توجد رسوم أو تجديد تلقائي. التجارب المشتركة مجانية.")}</p>`;
  if (a.admin)
    html += btn("admin", t("Founder dashboard", "لوحة المؤسس"), "Settings");
  else if (!a.active && a.remaining === null)
    html += btn(
      "trial",
      t("Start 7-day test trial", "بدء تجربة اختبار ٧ أيام"),
      "CalendarDays",
      "primary",
    );
  if (a.active && (a.tier === "business" || !owned.length))
    html += `<form id="createBusiness">${field("name", t("New fictional business", "منشأة افتراضية جديدة"), "", "text", 'maxlength="60" required')}${select("currency", t("Currency", "العملة"), ["SAR", "AED", "USD", "EUR"], "SAR")}${submit(t("Create workspace", "إنشاء مساحة عمل"))}</form>`;
  if (biz().role === "owner" && a.tier === "business")
    html += `<details><summary>${t("Share this business", "مشاركة المنشأة")}</summary><form id="team">${alias()}${select("role", t("Permission", "الصلاحية"), ["viewer", "editor", "remove"], "viewer")}${submit()}</form></details>`;
  html += s.businesses
    .filter((b) => b.role)
    .map((b) =>
      btn(
        "switch:" + b.id,
        esc(b.name) + " · " + n(b.role === "owner" ? "ownerRole" : b.role),
        "Store",
        "nav",
      ),
    )
    .join("");
  html += btn("logout", t("Sign out", "خروج"), "CircleUserRound");
  if (!a.admin)
    html += `<details><summary class="error">${t("Delete account and owned businesses", "حذف الحساب والمنشآت المملوكة")}</summary><form id="removeAccount">${password()}${submit(t("Delete permanently", "حذف نهائي"))}</form></details>`;
  modal(title(), `<div class="stack">${html}</div>`);
}
const engineLabel = (x) => (x === "e5" ? "E5" : "Qwen3 " + x.toUpperCase());
async function admin() {
  const data = await api("/local/admin"),
    m = data.model,
    g = data.chat;
  if (!s.account?.admin) return;
  modal(
    t("Founder dashboard", "لوحة المؤسس"),
    `<p>${t("Local test users", "حسابات الاختبار")} · ${num(data.members.length)} · ${t("Active trials", "تجارب نشطة")} · ${num(data.members.filter((x) => x.activeTrial).length)}<br>${t("Database", "قاعدة البيانات")} · ${data.health === "ok" ? t("Healthy", "سليمة") : t("Check required", "تحتاج مراجعة")}</p>
 <h2>${t("AI controls", "التحكم بالذكاء الاصطناعي")}</h2><p>${t("External providers disabled · 0 external requests · 0 SAR. Billing disabled.", "المزودون الخارجيون معطّلون · ٠ طلبات خارجية · ٠ ريال. الفوترة معطلة.")}</p>
 ${data.members.length ? `<form id="admin"><label>${t("Test account", "حساب الاختبار")}<select name="member">${data.members.map((m) => `<option value="${m.id}">${esc(m.alias)} · ${n(m.suspended ? "suspend" : m.tier)}</option>`).join("")}</select></label>${select("change", t("Action", "الإجراء"), ["none", "pro", "business", "suspend", "enable"], "none")}${submit()}</form>` : ""}
 <p>${t("Private test businesses", "منشآت الاختبار الخاصة")} · ${num(data.businessCount)}<br>${t("Trial duration (days)", "مدة التجربة بالأيام")} · ${num(data.trialDays)}<br>${t("Local backup files", "ملفات النسخ الاحتياطية المحلية")} · ${num(data.backupCount)}</p>
 <h2>${t("Local AI controls", "إدارة الذكاء المحلي")}</h2><p>${esc(m.model)} · CPU · ${m.available ? t("Installed", "مثبّت") : t("Missing", "غير متوفر")} · ${m.loaded ? t("Loaded", "قيد التشغيل") : t("Idle", "خامل")}<br>${t("Success / failures", "نجاح / فشل")} ${num(m.success)} / ${num(m.failures)} · ${num(m.meanMs)} ms · ${num(m.tokens)} ${t("input tokens", "رموز إدخال")} · 0 SAR<br>${t("Context / outputs / concurrency", "السياق / النتائج / التزامن")} · ${num(m.context)} / ${num(m.output)} / ${num(m.concurrency)}<br>${t("Last runtime error", "آخر خطأ في التشغيل")} · ${esc(m.last || "—")}</p>
 <p>Ollama · ${g.available ? engineLabel(g.selected) : t("E5 fallback", "البديل E5")} · ${g.loaded ? t("Loaded", "يعمل") : t("Idle", "في الانتظار")}<br>${t("Calls / failures", "طلبات / أخطاء")} ${num(g.success)} / ${num(g.failures)} · ${num(g.meanMs)} ms · VRAM ${num(g.vramMiB)} MiB · ${t("Last error", "آخر خطأ")} ${esc(g.last || "—")}</p>
 <form id="modelControl"><label>${t("Preferred local model", "النموذج المحلي المفضّل")}<select name="choice">${[...g.models, "e5"].map((x) => `<option value="${x}" ${x === g.selected ? "selected" : ""}>${engineLabel(x)}</option>`).join("")}</select></label><label>${t("LLM context in tokens", "طول السياق بالرموز")}<select name="window">${[2048, 4096].map((x) => `<option value="${x}" ${g.context === x ? "selected" : ""}>${num(x)}</option>`).join("")}</select></label><label><input type="checkbox" name="enabled" ${m.enabled ? "checked" : ""}>${t("Allow local model until restart", "السماح بالنموذج المحلي حتى إعادة التشغيل")}</label>${field("timeout", t("Timeout in seconds", "المهلة بالثواني"), m.timeout, "number", 'min="1" max="60" required')}${submit()}</form>
 <h2>${t("Audit log", "سجل التدقيق")}</h2>${data.events.map((r) => `<div class="line">${new Date(r.stamp * 1000).toLocaleDateString(t("en", "ar"))} · ${n(r.event)} · #${num(r.subject)}</div>`).join("")}`,
  );
}
export const accountActions = {
  credentials,
  account,
  admin,
  trial: async () => {
    await api("/local/trial", "POST");
    Object.assign(s, await api(""));
    account();
  },
  logout: async () => {
    await api("/local/logout", "POST");
    refresh();
  },
};
export const accountForms = {
  modelControl: async (d) => {
    await api(
      "/local/admin/model?enabled=" +
        !!d.enabled +
        "&timeout=" +
        d.timeout +
        "&choice=" +
        d.choice +
        "&window=" +
        d.window,
      "POST",
    );
    await admin();
  },
  credentials: async (d, f) => {
    await api("/local/" + f.dataset.kind, "POST", d);
    Object.assign(s, await api(""));
    account();
  },
  createBusiness: async (d) => refresh(await api("/local/business", "POST", d)),
  team: async (d) => {
    await api("/local/invite", "POST", { ...d, business: p.b });
    close();
    toast(t("Access updated", "تم تغيير الصلاحية"));
  },
  admin: async (d) => {
    if (
      confirm(
        t(
          "Apply this test account change?",
          "تطبيق التغيير على حساب الاختبار؟",
        ),
      )
    ) {
      await api("/local/admin", "POST", d);
      await admin();
    }
  },
  removeAccount: async (d) => {
    if (
      confirm(
        t(
          "Permanently remove this test account and all owned books?",
          "هل تريد حذف حساب الاختبار وجميع سجلاته المملوكة نهائياً؟",
        ),
      )
    ) {
      await api("/local/delete", "POST", { alias: s.account.alias, ...d });
      refresh();
    }
  },
};
