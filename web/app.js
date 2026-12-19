import {
  $,
  p,
  t,
  n,
  state as s,
  num,
  money,
  icon,
  orb,
  btn,
  ib,
  panel,
  esc,
  options,
  select,
  field,
  submit,
  modal,
  close,
  api,
  error,
  toast,
  save,
  business,
  periodName,
  currency,
} from "./ui.js";
import { dashboard, statements, table, metrics } from "./dashboard.js";
import { pages, actions, forms, extra } from "./features.js";
import { accountStatus } from "./account.js";
import { forget } from "./advice.js";
const modes = ["simple", "professional", "entrepreneur"];
const nav = {
  dashboard: "LayoutDashboard",
  transactions: "ArrowLeftRight",
  statements: "FileText",
  cashflow: "Wallet",
  budgets: "Target",
  studio: "BriefcaseBusiness",
  sim: "ChartNoAxesCombined",
  lab: "FlaskConical",
  reports: "ChartColumn",
  academy: "GraduationCap",
  ai: "",
  settings: "Settings",
};
const views = { dashboard, transactions, statements, ...pages };
const logo = () =>
  `<span class="brand" dir="ltr"><img src="/web/${dark() ? "dark" : "forward"}.svg" alt="">SirBusiness</span>`;
const dark = () =>
  p.theme === "dark" ||
  (p.theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
const demo = () => `<span class="demo">${t("Demo", "تجريبي")}</span>`;
const businessBtn = () =>
  btn(
    "business",
    `<span class="tile">${icon(["Coffee", "ShoppingBag", "Store", "Rocket"][p.b - 1] || "Building2")}</span><span>${business()}</span>${icon("ChevronsUpDown", 16)}`,
    "",
    "business",
  );
function navButton(k) {
  return btn(
    "go:" + k,
    (k === "ai" ? orb : "") + `<span>${n(k)}</span>`,
    nav[k],
    "nav " + (k === s.page ? "active" : ""),
    `title="${n(k)}" ${k === s.page ? 'aria-current="page"' : ""}`,
  );
}
function sidebar() {
  const groups = [
    [
      "dashboard",
      "transactions",
      "cashflow",
      "budgets",
      ...(p.mode === "professional" ? ["statements"] : []),
      "reports",
    ],
    ["ai", "sim", "studio", "lab", "academy"],
  ];
  if (p.mode === "entrepreneur")
    groups[0].splice(1, 0, groups[1].splice(2, 1)[0]);
  return `<aside>${logo()}${businessBtn()}<nav>${groups
    .map(
      (g, i) =>
        `<h3>${i ? t("Intelligence", "الذكاء المالي") : t("Workspace", "مساحة العمل")}</h3>${g
          .filter((k) => views[k])
          .map(navButton)
          .join("")}`,
    )
    .join(
      "",
    )}</nav><div class="bottom">${navButton("settings")}${btn("mode", `<span>${n(p.mode)}</span>${icon("ChevronDown", 16)}`, "Layers", "nav mode")}</div></aside>`;
}
function top() {
  return `<header><div class="row">${ib("menu", "PanelLeft", t("Toggle sidebar", "القائمة"))}<span class="divider"></span>${btn("search", `<span>${t("Search workspace…", "بحث في مساحة العمل…")}</span><kbd>Ctrl K</kbd>`, "Search", "search plain")}${businessBtn()}</div>
 <div class="row tools">${btn("language", t("العربية", "English"), "Globe", "plain lang")}${ib("theme", dark() ? "Sun" : "Moon", t("Change theme", "تغيير المظهر"))}${ib("alerts", "Bell", t("Financial alerts", "تنبيهات مالية"), "plain bell " + (s.summary.alerts.length ? "dot" : ""))}<span class="divider"></span>${btn("settings", "SB", "", "avatar", `aria-label="${n("settings")}"`)}</div></header>`;
}
const newButton = () =>
  btn("entry", t("Add transaction", "إضافة معاملة"), "Plus", "primary add");
const periodButton = () =>
  btn("period", periodName() + icon("ChevronDown", 15), "CalendarDays", "soft");
function draw() {
  document.documentElement.lang = t("en", "ar");
  document.documentElement.dir = t("ltr", "rtl");
  document.documentElement.className = dark() ? "dark" : "";
  document.title = n(s.page) + " · SirBusiness";
  $("#root").className = p.compact ? "compact" : "";
  $("#root").innerHTML =
    sidebar() +
    `<div class="body">${top()}<main>${accountStatus()}<div class="heading row between"><div class="row"><h1>${n(s.page)}</h1>${demo()}</div><div class="row controls">${periodButton()}${["dashboard", "transactions"].includes(s.page) ? newButton() : ""}</div></div><div id="content">${views[s.page]()}</div><footer>SirBusiness ${esc(s.version)} · ${business()} · ${t("Fictional data only", "بيانات افتراضية فقط")} · ${currency()} · <a href="/portfolio">${t("Portfolio", "الملف التعريفي")}</a> · ${btn("welcome", t("Set up demo", "إعداد التجربة"), "", "link")}</footer></main></div><div class="mobile">${navButton("dashboard")}${navButton("transactions")}${ib("entry", "Plus", t("Add transaction", "إضافة معاملة"), "primary")}${views.ai ? navButton("ai") : navButton("statements")}${ib("menu", "Menu", t("Menu", "القائمة"))}</div>`;
  if (s.page === "transactions") filter();
}
let token = 0;
async function load() {
  const id = ++token;
  const root = $("#root");
  root.inert = true;
  root.setAttribute("aria-busy", "true");
  let data;
  try {
    data = await api("/" + p.b + "?period=" + p.period);
  } catch (e) {
    if (id === token) {
      root.innerHTML = `<div class="empty"><a href="/">${t("Reload workspace", "إعادة تحميل مساحة العمل")}</a></div>`;
    }
    throw e;
  } finally {
    if (id === token) {
      root.inert = false;
      root.removeAttribute("aria-busy");
    }
  }
  if (id !== token) return;
  forget();
  Object.assign(s, data);
  save();
  draw();
}
function go(page, filter = "", term = "") {
  close();
  if (page === "settings") return settings();
  Object.assign(s, { page, term, filter, limit: 30, settled: "allPayments" });
  draw();
  window.scrollTo(0, 0);
}
function transactions() {
  return `<div class="panel"><div class="filters"><input id="term" type="search" aria-label="${t("Search", "بحث")}" value="${esc(s.term)}" placeholder="${t("Search transactions", "بحث في المعاملات")}"><select id="filter" aria-label="${t("Category", "الفئة")}"><option value="">${t("All categories", "جميع الفئات")}</option><option value="out" ${s.filter === "out" ? "selected" : ""}>${n("expenses")}</option><option value="in" ${s.filter === "in" ? "selected" : ""}>${n("revenue")}</option>${options([...new Set(Object.values(s.categories).flat())], s.filter)}</select><select id="settled" aria-label="${t("Payment status", "حالة السداد")}">${options(["allPayments", "paid", "unpaid"], s.settled)}</select><select id="sort" aria-label="${t("Sort", "الترتيب")}">${options(["latest", "oldest", "largest"], s.sort)}</select>${extra()}</div><div id="results"></div></div>`;
}
function filter() {
  const k = s.filter;
  const found = s.entries.filter(
    (r) =>
      (!s.settled ||
        s.settled === "allPayments" ||
        Boolean(r.paid && r.paid <= s.summary.end) ===
          (s.settled === "paid")) &&
      (!k ||
        k === r.category ||
        (k === "in" && r.kind === "sale") ||
        (k === "out" && ["expense", "cost"].includes(r.kind))) &&
      [r.title, r.arabic, r.day, n(r.category), r.notes, n(r.kind)]
        .join(" ")
        .toLowerCase()
        .includes(s.term.toLowerCase()),
  );
  if (s.sort === "oldest") found.reverse();
  if (s.sort === "largest") found.sort((a, b) => b.cents - a.cents);
  $("#results").innerHTML =
    table(found.slice(0, s.limit)) +
    (s.limit < found.length ? btn("more", t("Show more", "عرض المزيد")) : "");
}
function entry(id) {
  const r = s.entries.find((x) => x.id == id) || {},
    k = r.kind || "sale",
    d = r.day || s.summary.end;
  modal(
    id
      ? t("Edit transaction", "تعديل المعاملة")
      : t("Add transaction", "إضافة معاملة"),
    `<form id="record" data-id="${id || ""}"><p>${business()} · ${t("Fictional data only", "بيانات افتراضية فقط")}</p><div class="grid">${select("kind", t("Type", "النوع"), Object.keys(s.categories), k)}${select("category", t("Category", "الفئة"), s.categories[k], r.category)}</div>${field("title", t("Description", "الوصف"), p.ar && r.arabic ? r.arabic : r.title, "text", 'maxlength="100" required')}<div class="grid">${field("amount", t("Amount", "المبلغ") + " (" + currency() + ")", r.cents ? r.cents / 100 : "", "number", 'min=".01" max="100000000" step=".01" required')}${field("day", t("Transaction date", "تاريخ المعاملة"), d, "date", 'min="2000-01-01" max="2099-12-31" required')}</div><div class="grid"><label class="check"><input type="checkbox" name="settled" ${!id || r.paid ? "checked" : ""}>${t("Paid", "تم السداد")}</label>${field("paid", t("Payment date", "تاريخ السداد"), r.paid || d, "date", 'max="2099-12-31" required')}</div><label class="check"><input type="checkbox" name="fixed" ${r.fixed ? "checked" : ""}>${t("Fixed expense", "مصروف ثابت")}</label>${id ? "" : select("repeat", t("Occurrences including this month", "عدد التكرارات مع هذا الشهر"), [1, 2, 3, 4, 6, 12], 1)}${field("notes", t("Notes (optional)", "ملاحظات اختيارية"), r.notes, "text", 'maxlength="400"')}<div class="row between">${id ? btn("delete:" + id, t("Delete", "حذف"), "Trash2", "danger") : "<span></span>"}${submit(t("Save transaction", "حفظ المعاملة"))}</div></form>`,
  );
  updateEntry();
}
function updateEntry(changed) {
  const f = $("#record").elements,
    k = f.kind.value,
    cash = !["expense", "sale", "cost"].includes(k);
  if (changed === "kind") f.category.innerHTML = options(s.categories[k]);
  if (cash) f.settled.checked = true;
  f.settled.disabled = cash;
  f.paid.disabled = !f.settled.checked || cash;
  if (cash || changed === "day") f.paid.value = f.day.value;
  f.paid.min = f.day.value;
  f.fixed.parentElement.hidden = k !== "expense";
}
function settings() {
  modal(
    n("settings"),
    `<form id="prefs">${btn("account", t("Local test account", "حساب اختبار محلي"), "CircleUserRound")}${select("mode", t("Experience", "التجربة"), modes, p.mode)}${select("theme", t("Appearance", "المظهر"), ["light", "dark", "system"], p.theme)}${select("digits", t("Numerals", "الأرقام"), ["latn", "arab"], p.digits)}${btn("language", t("العربية", "English"), "Globe")}${btn("welcome", t("Set up demo", "إعداد التجربة"), "SlidersHorizontal")}${p.b > 4 ? "" : btn("reset", t("Reset", "إعادة ضبط") + " · " + business(), "RefreshCw", "danger")}${submit()}</form>`,
  );
}
function welcome() {
  modal(
    logo(),
    `<form id="welcome"><h2>${t("Your business. Smarter decisions.", "أرقامك أوضح، قراراتك أذكى.")}</h2><p>${t("Choose a fictional business to explore. No account or card needed.", "اختر منشأة افتراضية للتجربة. لا حاجة لحساب أو بطاقة.")}</p><label>${t("Business", "النشاط")}<select name="b">${s.businesses
      .filter((b) => b.id <= 4)
      .map(
        (b) =>
          `<option value="${b.id}" ${b.id === p.b ? "selected" : ""}>${esc(t(b.name, b.ar))}</option>`,
      )
      .join(
        "",
      )}</select></label><label>${t("Main objective", "الهدف الرئيسي")}<select name="mode">${[t("Track daily finances", "تتبع الماليات اليومية"), t("Analyze financial statements", "تحليل القوائم المالية"), t("Plan a new business", "تخطيط مشروع جديد")].map((v, i) => `<option value="${modes[i]}">${v}</option>`).join("")}</select></label><div class="grid">${select("size", t("Team size", "حجم الفريق"), ["solo", "small", "large"], p.size)}${select("experience", t("Financial experience", "الخبرة المالية"), ["learning", "experienced"], p.experience)}</div><p id="recommend"></p>${select("theme", t("Appearance", "المظهر"), ["light", "dark", "system"], p.theme)}${btn("language", t("العربية", "English"), "Globe")}${submit(t("Explore demo", "استكشف التجربة"))}</form>`,
  );
  const f = $("#welcome");
  f.elements.mode.value = p.mode;
  const recommend = () => {
    const mode =
      +f.elements.b.value === 4 || f.elements.mode.value === "entrepreneur"
        ? "entrepreneur"
        : f.elements.experience.value === "experienced" ||
            f.elements.mode.value === "professional" ||
            f.elements.size.value === "large"
          ? "professional"
          : "simple";
    $("#recommend").textContent =
      t("Recommended experience · ", "التجربة المقترحة · ") + n(mode);
    f.dataset.recommended = mode;
  };
  f.onchange = recommend;
  recommend();
}
function period() {
  modal(
    t("Reporting period", "فترة التقرير"),
    `<form id="period">${field("year", t("Year", "السنة"), p.period.slice(0, 4), "number", 'min="2000" max="2099" required')}<label>${t("View", "العرض")}<select name="suffix">${[...Array.from({ length: 12 }, (_, i) => "-" + String(i + 1).padStart(2, "0")), "-Q1", "-Q2", "-Q3", "-Q4", ""].map((k) => `<option value="${k}" ${k === p.period.slice(4) ? "selected" : ""}>${k.includes("Q") ? t("Quarter ", "الربع ") + num(+k[2]) : k ? new Date(2026, +k.slice(1) - 1, 1).toLocaleString(t("en", "ar"), { month: "long" }) : t("Full year", "السنة كاملة")}</option>`).join("")}</select></label>${submit(t("Apply", "تطبيق"))}</form>`,
  );
}
function search() {
  modal(
    t("Search workspace", "بحث في مساحة العمل"),
    `<input type="search" id="find" aria-label="${t("Search", "بحث")}" placeholder="${t("Find pages or transactions", "ابحث في الصفحات والمعاملات")}"><div id="matches"></div>`,
  );
  $("#find").focus();
  matches();
}
function matches() {
  const q = $("#find").value.toLowerCase();
  $("#matches").innerHTML =
    Object.keys(views)
      .filter((k) => n(k).toLowerCase().includes(q))
      .map(navButton)
      .join("") +
    (q
      ? table(
          s.entries
            .filter((r) => (r.title + r.arabic).toLowerCase().includes(q))
            .slice(0, 5),
          true,
        )
      : "");
}
function metric(k) {
  const a = s.summary,
    formula = [
      t(
        "Sales recorded in this period, including unpaid sales.",
        "مبيعات الفترة بما فيها غير المحصلة.",
      ),
      t(
        "Direct costs plus operating expenses.",
        "التكاليف المباشرة والمصروفات التشغيلية.",
      ),
      t(
        "Revenue less direct costs and operating expenses.",
        "الإيرادات ناقص التكاليف المباشرة والمصروفات التشغيلية.",
      ),
      t(
        "Opening cash plus net cash movements.",
        "رصيد أول الفترة مضافاً إليه صافي التدفقات.",
      ),
    ][metrics.indexOf(k)];
  modal(
    n(k),
    `<h1>${money(a[k])}</h1><p>${formula}</p><p>${t("Previous period", "الفترة السابقة")} · ${money(a.previous[k])}</p>${btn("go:statements", n("statements"), "FileText")} ${btn(k === "expenses" ? "category:out" : k === "revenue" ? "category:in" : "go:transactions", n("transactions"))}`,
  );
}
async function act(action) {
  let [k, v] = action.split(":");
  if (actions[k]) return actions[k](v, { go, load, draw });
  switch (k) {
    case "go":
      return go(v);
    case "close":
      return close();
    case "menu":
      if (innerWidth <= 950)
        return modal(
          logo(),
          sidebar().split("</nav>")[0].split("<nav>")[1] +
            navButton("settings") +
            btn("mode", n(p.mode), "Layers"),
        );
      p.compact = !p.compact;
      break;
    case "period":
      return period();
    case "drill":
      p.period = v.slice(0, 7);
      s.page = "transactions";
      s.term = v.length > 7 ? v : "";
      s.filter = "";
      return load();
    case "journal": {
      const ctx = s.summary;
      const lines = await api("/" + p.b + "/journal?period=" + p.period);
      if (
        ctx !== s.summary ||
        (s.page !== "statements" && s.page !== "reports")
      )
        return;
      return modal(
        t("Journal · equal debit and credit", "اليومية · تساوي المدين والدائن"),
        `<div class="scroll"><table><thead><tr>${[t("Date", "التاريخ"), t("Entry", "القيد"), t("Debit", "مدين"), t("Credit", "دائن"), t("Amount", "المبلغ")].map((x) => `<th>${x}</th>`).join("")}</tr></thead><tbody>${lines.map((l) => `<tr><td>${l.day}</td><td>#${l.id} ${esc((p.ar && l.arabic) || l.title)}</td><td>${n(l.dr)}</td><td>${n(l.cr)}</td><td>${money(l.amount)}</td></tr>`).join("")}</tbody></table></div><p>${t("Each side totals", "مجموع كل طرف")} ${money(lines.reduce((a, b) => a + b.amount, 0))}</p>`,
      );
    }
    case "business":
      return modal(
        t("Switch business", "تبديل المنشأة"),
        s.businesses
          .map((b) =>
            btn(
              "switch:" + b.id,
              esc(t(b.name, b.ar)),
              b.id === p.b ? "Check" : "Store",
              "nav",
            ),
          )
          .join("") +
          btn(
            "stress",
            t("Load a struggling startup", "تحميل نموذج مشروع متعثر"),
            "BriefcaseBusiness",
            "nav",
          ) +
          btn(
            "account",
            t("Local test account", "حساب اختبار محلي"),
            "CircleUserRound",
          ),
      );
    case "stress":
      if (
        !confirm(
          t(
            "Add three difficult months to Seed Startup? This requires September–November 2026 to be empty.",
            "إضافة ثلاثة أشهر متعثرة لمشروع بذرة؟ يتطلب ذلك خلو سبتمبر إلى نوفمبر ٢٠٢٦ من المعاملات.",
          ),
        )
      )
        return;
      await api("/demo/stress", "POST");
      p.period = "2026-11";
      p.b = 4;
      s.page = "budgets";
      close();
      return load();
    case "switch":
      p.b = +v;
      s.page = "dashboard";
      s.term = s.filter = "";
      close();
      return load();
    case "mode":
      return modal(
        t("Experience mode", "وضع الاستخدام"),
        modes
          .map((m) =>
            btn("set:" + m, n(m), m === p.mode ? "Check" : "Layers", "nav"),
          )
          .join(""),
      );
    case "set":
      p.mode = v;
      close();
      break;
    case "settings":
      return settings();
    case "welcome":
      return welcome();
    case "search":
      return search();
    case "language": {
      const w = $("dialog[open] #welcome");
      p.ar = !p.ar;
      close();
      save();
      draw();
      if (w) welcome();
      return;
    }
    case "theme":
      p.theme = dark() ? "light" : "dark";
      break;
    case "alerts":
      return modal(
        t("Financial alerts", "التنبيهات المالية"),
        s.summary.alerts.map((a) => `<p>${n(a)}</p>`).join("") ||
          `<p>${t("No thresholds triggered this period.", "لم تتجاوز المؤشرات الحدود في هذه الفترة.")}</p>`,
      );
    case "metric":
      return metric(v);
    case "category":
      return go("transactions", v);
    case "entry":
      return entry(v);
    case "more":
      s.limit += 30;
      return filter();
    case "delete":
    case "reset":
      if (
        confirm(
          k === "reset"
            ? t(
                "Replace this business’s fictional data and plans with defaults?",
                "استبدال بيانات وخطط هذه المنشأة بالبيانات الافتراضية؟",
              )
            : t("Delete this transaction?", "حذف المعاملة؟"),
        )
      ) {
        await api(
          "/" + p.b + (k === "reset" ? "/reset" : "/entries/" + v),
          k === "reset" ? "POST" : "DELETE",
        );
        close();
        await load();
      }
      return;
  }
  save();
  draw();
}
document.addEventListener("click", (e) => {
  let el = e.target.closest("[data-act]");
  if (el) act(el.dataset.act).catch(error);
});
document.addEventListener("input", (e) => {
  if (e.target.id === "term") {
    s.term = e.target.value;
    s.limit = 30;
    filter();
  }
  if (e.target.id === "find") matches();
});
document.addEventListener("change", (e) => {
  let el = e.target;
  if (el.closest("#record")) updateEntry(el.name);
  if (["sort", "filter", "settled"].includes(el.id)) {
    s[el.id] = el.value;
    s.limit = 30;
    filter();
  }
  if (el.id === "measure") {
    s.measure = el.value;
    draw();
  }
  if (el.id === "span") {
    s.span = +el.value;
    draw();
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target,
    d = Object.fromEntries(new FormData(f)),
    id = f.dataset.id,
    button = f.querySelector("[type=submit]");
  if (button) button.disabled = true;
  try {
    if (forms[f.id]) return await forms[f.id](d, f, { load, go, draw });
    if (f.id === "record") {
      d.fixed = !!d.fixed;
      d.paid = f.elements.settled.checked ? f.elements.paid.value : null;
      delete d.settled;
      const old = s.entries.find((x) => x.id == id);
      if (old?.arabic && d.title === old.arabic) d.title = old.title;
      const repeat = Number(d.repeat || 1);
      delete d.repeat;
      if (
        repeat > 1 &&
        !confirm(
          t(
            "Record this entry for " +
              repeat +
              " consecutive months, including this month?",
            "تسجيل المعاملة لمدة " +
              num(repeat) +
              " أشهر متتالية بما فيها هذا الشهر؟",
          ),
        )
      )
        return;
      await api(
        "/" + p.b + "/entries" + (id ? "/" + id : "?repeat=" + repeat),
        id ? "PUT" : "POST",
        d,
      );
      if (d.day < s.summary.start || d.day > s.summary.end)
        p.period = d.day.slice(0, 7);
      s.term = s.filter = "";
      toast(t("Transaction saved", "تم حفظ المعاملة"));
    } else if (f.id === "prefs") Object.assign(p, d);
    else if (f.id === "period") p.period = String(+d.year) + d.suffix;
    else if (f.id === "welcome") {
      Object.assign(p, d, { b: +d.b, mode: f.dataset.recommended });
      s.page = "dashboard";
    }
    close();
    await load();
  } catch (err) {
    error(err);
  } finally {
    if (button) button.disabled = false;
  }
});
document.addEventListener("keydown", (e) => {
  if (
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing &&
    e.target.matches("#ask textarea")
  ) {
    e.preventDefault();
    e.target.form.requestSubmit();
    return;
  }
  if (e.ctrlKey && e.key.toLowerCase() === "k") {
    e.preventDefault();
    if (!$("dialog").open) search();
  }
});
matchMedia("(prefers-color-scheme: dark)").onchange = () => {
  if (p.theme === "system") draw();
};
async function start() {
  Object.assign(s, await api(""));
  if (!/^(20\d{2})(-(0[1-9]|1[0-2]|Q[1-4]))?$/.test(p.period))
    p.period = "2026-11";
  if (!s.businesses.some((b) => b.id === p.b)) p.b = 1;
  await load();
}
if ("serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js").catch(() => {});
start().catch((e) => {
  error(e);
  $("#root").innerHTML =
    '<p class="empty"><a href="/">Retry · إعادة المحاولة</a></p>';
});
