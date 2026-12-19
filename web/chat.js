import {
  $,
  p,
  t,
  n,
  state as s,
  money,
  pct,
  num,
  orb,
  btn,
  rows,
  esc,
  api,
  submit,
  toast,
  periodName,
  business,
  modal,
  close,
} from "./ui.js";
let threads = [],
  index = 0,
  pending,
  failed = "",
  rules = false,
  model;
const active = () =>
  threads[index] ?? (threads[index] = { title: "", items: [] });
export function forget() {
  pending?.abort();
  pending = null;
  threads = [];
  index = 0;
  failed = "";
  model = null;
  stage = "";
  draft = "";
  attachment = null;
}
const storeKey = () => `sage-${p.b}-${p.period}`;
const saved = () =>
  !s.account && p.b <= 4 && sessionStorage.getItem(storeKey());
function remember() {
  if (saved())
    sessionStorage.setItem(
      storeKey(),
      JSON.stringify(
        threads.map((x) => ({
          title: x.title,
          questions: x.items.map((y) => y.text),
        })),
      ),
    );
}
import { engine, explain, edits } from "./answer.js";
function badge() {
  if (rules || model?.enabled === false) return engine("rules");
  if (!model) return t("Checking local models…", "جارٍ التحقق من النماذج…");
  const g = model.chat;
  if (
    active().consent &&
    !active().file &&
    model.cloud?.state === "ready" &&
    !model.cloud.cooldown &&
    model.cloud.availableNow > 0 &&
    model.cloud.remaining >= 1
  )
    return "Gemini · " + model.cloud.model;
  return g?.available && !g.last
    ? engine(g.selected) +
        (g.loaded
          ? t(" · ready", " · جاهز")
          : t(" · on demand", " · عند الطلب"))
    : engine(model.available ? "model" : "rules");
}
let stage = "",
  draft = "";
function render() {
  if (s.page !== "ai") return;
  $("#content").innerHTML = ai();
  const box = $(".chat");
  const last =
    box.querySelector(".live") || box.querySelector(".chat > b:last-of-type");
  if (last && matchMedia("(max-width:620px)").matches)
    last.scrollIntoView({ block: "start" });
  else if (last)
    box.scrollTop +=
      last.getBoundingClientRect().top - box.getBoundingClientRect().top;
}
function starter(a) {
  const last = a.items.at(-1)?.r;
  if (last?.source === "objective")
    return p.ar
      ? ["وش أكبر بند مصروفات؟", "اشرح لي اقتراحك السابق"]
      : ["Which expense changed most?", "Explain the previous recommendation"];
  if (last?.tool === "goal")
    return p.ar
      ? ["وش أكبر بند مصروفات؟", "توقع الربح لثلاثة أشهر"]
      : ["Which expense changed the most?", "Forecast profit for three months"];
  if (last?.tool === "stress")
    return p.ar
      ? ["كم تكفي السيولة الحالية؟"]
      : ["How long will cash cover expenses?"];
  if (a.file)
    return p.ar
      ? ["لخص بيانات الملف", "كم صافي الربح؟"]
      : ["Summarize the file", "Net profit"];
  if (Object.keys(last?.active || {}).length)
    return p.ar
      ? [
          "طيب ولو خفضت المصاريف ٥٪ كمان؟",
          "ولو المبيعات نزلت ٨٪؟",
          "قارن النتيجة بالأصل ثم ألغ السيناريو",
        ]
      : [
          "Cut expenses 5% too",
          "What if sales fall 8%?",
          "Compare with actuals and reset scenario",
        ];
  if (last?.tool === "forecast")
    return p.ar ? ["كيف أزيد أرباحي؟"] : ["How can I improve profit?"];
  return p.ar
    ? ["وش تتوقع ربح الشهر الجاي؟", "وش تنصحني؟"]
    : ["Forecast next month’s profit", "What would you recommend?"];
}
export function ai() {
  if (!threads.length && saved()) {
    try {
      threads = JSON.parse(saved()).map((x) => ({
        title: String(x.title),
        items: x.questions.map((q) => ({ text: String(q) })),
      }));
    } catch {
      sessionStorage.removeItem(storeKey());
    }
  }
  const a = active();
  if (!model)
    api("/local/model/status")
      .then((r) => {
        model = r;
        if ($("#engine")) $("#engine").textContent = badge();
      })
      .catch(() => {});
  const prompts = p.ar
    ? [
        "كيف وضع مشروعي؟",
        "كم ربحت؟",
        "ليش المصاريف زادت؟",
        "لو رفعت السعر ١٠٪ ايش بيصير؟",
        "كم عندي فلوس؟",
        "طيب مقارنة بالشهر اللي فات؟",
      ]
    : [
        "How is my business performing?",
        "Net profit",
        "Why did expenses rise?",
        "What if prices rise 10%?",
        "Cash balance",
        "Compare with last month",
      ];
  const activeChanges = a.items.at(-1)?.r?.active;
  const more = starter(a);
  const suggestions = a.file ? more : [...new Set([...more, ...prompts])];
  return `<section class="panel sage"><div class="row between"><div class="row"><span class="pulse ${pending ? "working" : failed ? "failed" : rules ? "offline" : a.items.length ? "done" : ""}">${orb}</span><div><h2 id="engine">${badge()}</h2><small>${business()} · ${periodName()} · ${n(p.mode)}</small></div></div><div class="row">${btn("providers", rules ? t("Rules", "القواعد") : a.consent ? (a.provider === "auto" ? t("Auto", "تلقائي") : t("Cloud AI", "الذكاء السحابي")) : t("Local AI", "الذكاء المحلي"), "", "soft", pending ? "disabled" : "")}${btn("threads", t("Chats", "المحادثات"))}${btn("fresh", t("New chat", "محادثة جديدة"), "Plus")}</div></div>
 ${a.file ? `<div class="fileScope">${t("File only", "الملف فقط")} · ${esc(a.file.name)} ${btn("detach", t("Detach", "إزالة"), "X", "link")}</div>` : activeChanges && Object.keys(activeChanges).length ? `<div class="fileScope">${t("Active scenario", "السيناريو النشط")} · ${edits(activeChanges)} ${btn("resetSimulation", t("Reset scenario", "إلغاء المحاكاة"), "", "soft", pending ? "disabled" : "")}</div>` : ""}
 <div class="chat" aria-live="polite">${a.items.length ? a.items.map(({ text, r }, i) => `<b dir="auto">${esc(text)}</b>${r ? explain(r) + btn("copyAnswer:" + i, t("Copy", "نسخ"), "", "link") : ""} ${btn("again:" + i, t("Regenerate", "إعادة توليد الرد"), "", "link")}`).join("") : `<div class="hello">${orb}<h2>${t("What would you like to understand about", "ما الذي تود معرفته عن")} ${business()}${t("?", "؟")}</h2><p>${t("Ask about your results, compare periods or test a decision. Your financial records stay unchanged.", "اسأل عن النتائج أو قارن الفترات أو اختبر قراراً مالياً. تبقى سجلاتك كما هي.")}</p></div>`}${draft ? `<div dir="auto" class="live">${esc(draft)}</div>` : ""}</div>
 <div class="row prompts">${suggestions.map((q) => btn("ask:" + q, q, "", "soft", pending ? "disabled" : "")).join("")}</div>
 ${pending ? `<div role="status">${stage === "facts" ? t("Figures checked. Writing the explanation…", "تم التحقق من الأرقام. جارٍ إعداد الشرح…") : t("Checking figures…", "جارٍ مراجعة الأرقام…")} ${btn("stopChat", t("Stop", "إيقاف"))}</div>` : `${failed ? btn("retry", t("Unable to answer · Retry", "تعذر الرد · أعد المحاولة")) : ""}<form id="ask"><textarea dir="auto" aria-label="${n("ai")}" placeholder="${t("Ask about your figures…", "اسأل عن أرقامك…")}" name="text" rows="2" maxlength="600" required></textarea><div class="row between">${btn("document", t("Review file", "تحليل ملف"), "Upload")}${btn("switchEngine", rules ? t("Use local AI", "استخدم الذكاء المحلي") : t("Use rules only", "استخدم القواعد فقط"), "", "link")}${submit(t("Send", "إرسال"))}</div></form>`}
 <small>${t("Use fictional data only. Verify figures and assumptions before acting.", "استخدم بيانات افتراضية فقط. راجع الأرقام والافتراضات قبل اتخاذ القرار.")}</small></section>`;
}
export async function ask(text, replay = null) {
  if (pending || !text?.trim()) return;
  if (pending) return;
  const c = (pending = new AbortController()),
    a = active();
  a.id ||= crypto.randomUUID();
  failed = "";
  draft = text;
  stage = "routing";
  const prior = replay?.prior ?? a.items.at(-1)?.r?.context ?? "";
  const item = { text, prior };
  render();
  try {
    const res = await fetch(`/api/${p.b}/conversation?period=${p.period}`, {
      method: "POST",
      signal: AbortSignal.any([c.signal, AbortSignal.timeout(125000)]),
      headers: { "Content-Type": "application/json", "X-SirBusiness": "demo" },
      body: JSON.stringify({
        text,
        thread: a.id,
        context: prior,
        document: a.file?.key || "",
        local: !rules,
        provider: a.provider || "local",
        consent: !!a.consent,
        mode: p.mode,
        language: t("en", "ar"),
      }),
    });
    if (!res.ok) throw Error();
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "",
      complete = false;
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        const r = JSON.parse(line);
        if (c.signal.aborted) return;
        if (r.stage === "error") throw Error();
        if (r.stage === "routing") continue;
        if (!item.r) {
          a.title ||= text.slice(0, 36);
          if (replay && replay === a.items.at(-1)) a.items.pop();
          a.items.push(item);
          if (a.items.length > 20) a.items.shift();
        }
        item.r = r;
        draft = "";
        stage = r.stage;
        if (stage === "final") {
          complete = true;
          remember();
        } else render();
      }
    }
    if (!complete) throw Error();
  } catch {
    if (!c.signal.aborted) failed = text;
  } finally {
    if (pending === c) {
      pending = null;
      draft = "";
      model = null;
      render();
    }
  }
}
export const chatActions = {
  providers: async () => {
    const a = active();
    const info = await api("/local/model/status");
    if (a !== active() || pending) return;
    const g = info.cloud,
      ready = info.enabled && g?.state === "ready" && p.b <= 3 && !a.file;
    modal(
      t("Choose an AI provider", "اختيار محرك المساعد"),
      `
    <div class="privacy"><h3>${esc(g.model)}</h3>
    <p>${t("Local AI keeps requests on this device. Auto prefers Gemini when available. Cloud AI requests Gemini and falls back locally if blocked. Each reply shows the provider used.", "يحفظ الوضع المحلي الطلبات على جهازك. يفضّل الوضع التلقائي Gemini عند توفره. يطلب الوضع السحابي Gemini ويعود إلى المعالجة المحلية عند التعذّر. يظهر المحرك المستخدم في كل رد.")}</p>
    <p>${t("Choosing Auto or Cloud authorizes sending this chat’s new questions, selected assumptions and necessary financial totals to Google. Free-tier content may be used for product improvement and reviewed by people. Never include personal, banking, confidential or real data. Attachments, edited demos and private books stay local.", "باختيار التلقائي أو السحابي تسمح بإرسال الأسئلة الجديدة في هذه المحادثة والافتراضات اللازمة وإجماليات مالية محددة إلى Google. قد يستخدم Google المحتوى المجاني لتحسين المنتجات وقد يراجعه أشخاص. تجنّب البيانات الشخصية والمصرفية والسرية والحقيقية. تبقى الملفات والتجارب المعدّلة والحسابات الخاصة محلية.")}</p>
    <p>${ready ? t("Free status confirmed during setup. Requests remaining in the rolling 24-hour app limit", "تم تأكيد الخطة المجانية أثناء الإعداد. عدد الطلبات المتبقية ضمن حد التطبيق خلال ٢٤ ساعة") + " · " + num(g.remaining) : t("Cloud is unavailable. Use Configure Gemini.cmd with a verified free project and an eligible demo. No billing.", "السحابة غير متاحة. استخدم Configure Gemini.cmd مع مشروع مجاني مؤكد وبيانات تجريبية مؤهلة دون فوترة.")}</p>
    ${ready && (g.cooldown || g.availableNow < 2) ? `<p class="notice">${t("Cloud requests limited. Local fallback is available.", "الطلبات السحابية محدودة حالياً. المساعد المحلي متاح.")}</p>` : ""}
    ${ready ? `<small>${t("App limits per minute and per rolling day", "حدود التطبيق للدقيقة واليوم المتحرك")} · ${num(g.rpm)} / ${num(g.rpd)} · ${t("Estimated input tokens left this minute", "رموز الإدخال المتبقية تقديريًا لهذه الدقيقة")} ${num(g.inputTokensRemaining)}</small>` : ""}
    <p>${t("Up to two requests per turn. Google quota is project-specific. Choose Local to withdraw consent.", "حتى طلبين لكل سؤال. حصة Google تعتمد على المشروع. اختر المحلي لسحب الإذن.")}</p>
    <div class="row">${btn("chooseAI:local", t("Local AI", "محلي"), "", "primary")}${btn("chooseAI:auto", t("Allow Auto", "السماح بالتلقائي"), "", "soft", ready ? "" : "disabled")}${btn("chooseAI:cloud", t("Allow Cloud AI", "السماح بالسحابي"), "", "soft", ready ? "" : "disabled")}</div></div>`,
    );
  },
  chooseAI: (value) => {
    if (!["local", "cloud", "auto"].includes(value)) return;
    active().provider = value;
    active().consent = value !== "local";
    model = null;
    rules = false;
    close();
    render();
  },
  resetSimulation: () =>
    ask(
      t(
        "Compare with actuals and reset scenario",
        "قارن النتيجة بالأصل ثم ألغ السيناريو",
      ),
    ),
  stopChat: () => {
    pending?.abort();
    const last = active().items.at(-1)?.r;
    if (last?.stage === "facts") {
      last.stage = "final";
      last.narrativeFailure = "stopped";
    }
    pending = null;
    draft = "";
    render();
  },
  retry: () => ask(failed),
  again: (i) => ask(active().items[i].text, active().items[i]),
  detach: () => {
    if (!pending) {
      delete active().file;
      render();
    }
  },
  attach: () => {
    if (!pending && attachment) {
      active().file = attachment;
      active().provider = "local";
      active().consent = false;
      attachment = null;
      close();
      render();
    }
  },
  copyAnswer: (i) =>
    navigator.clipboard
      .writeText(
        document.querySelectorAll(".chat>b")[i].nextElementSibling.innerText,
      )
      .then(() => toast(t("Copied", "تم النسخ"))),
  switchEngine: () => {
    rules = !rules;
    active().provider = "local";
    active().consent = false;
    render();
  },
  fresh: () => {
    if (pending) return;
    threads.unshift({ title: "", items: [] });
    threads.length = Math.min(threads.length, 10);
    index = 0;
    failed = "";
    remember();
    render();
  },
  threads: () => {
    if (!pending)
      modal(
        t("Recent chats", "آخر المحادثات"),
        `<p>${t("Up to ten chats, twenty questions each. Refresh clears answers.", "عشر محادثات بحد أقصى وعشرون سؤالاً لكل منها. تُمسح الإجابات عند التحديث.")}</p>${threads.map((a, i) => `<div class="line">${btn("thread:" + i, esc(a.title || t("New chat", "محادثة جديدة")))}${btn("renameThread:" + i, t("Rename", "تسمية"), "", "link")}${btn("dropThread:" + i, t("Delete", "حذف"), "", "link")}</div>`).join("")}${!s.account && p.b <= 4 ? btn("keep", saved() ? t("Forget saved questions", "انسَ الأسئلة المحفوظة") : t("Keep demo questions in this tab", "احفظ أسئلة التجربة في هذا التبويب")) : ""}${btn("clear", t("Clear all", "مسح الكل"), "", "danger")}`,
      );
  },
  thread: (i) => {
    index = +i;
    failed = "";
    close();
    render();
  },
  renameThread: (i) => {
    const title = prompt(t("Chat title", "عنوان المحادثة"), threads[i].title);
    if (title?.trim()) threads[i].title = title.slice(0, 50);
    remember();
    chatActions.threads();
  },
  dropThread: (i) => {
    threads.splice(+i, 1);
    index = 0;
    remember();
    close();
    render();
  },
  clear: () => {
    sessionStorage.removeItem(storeKey());
    forget();
    close();
    render();
  },
  keep: () => {
    if (saved()) sessionStorage.removeItem(storeKey());
    else {
      sessionStorage.setItem(storeKey(), "[]");
      remember();
    }
    chatActions.threads();
  },
  document: () => {
    attachment = null;
    return modal(
      t("Local file review", "مراجعة ملف محلي"),
      `<p>${t("Fictional data only · 1 MB. CSV and XLSX use the transaction template. TXT and PDF accept Revenue: 100 and Expenses: 70 on separate lines. Only verified fields can be attached.", "بيانات افتراضية فقط · ١ ميجابايت. استخدم قالب المعاملات للجداول. اكتب الإيرادات: ١٠٠ والمصروفات: ٧٠ في سطرين منفصلين للنص وPDF. تُرفق الحقول المتحقق منها فقط.")}</p><form id="analyze"><input required name="file" type="file" accept=".txt,.pdf,.csv,.xlsx">${submit(t("Preview", "معاينة"))}</form><div id="extract"></div>`,
    );
  },
};
let attachment = null;
export async function analyze(d) {
  const a = active();
  a.id ||= crypto.randomUUID();
  attachment = null;
  const el = $("#extract"),
    file = d.file;
  el.replaceChildren();
  if (file.size > 1000000) throw Error("413");
  const reader = new FileReader();
  const content = await new Promise((resolve, reject) => {
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
  const r = await api(
    "/" + p.b + "/analyze?period=" + p.period + "&thread=" + a.id,
    "POST",
    {
      format: file.name.split(".").pop().toLowerCase(),
      content,
    },
  );
  if (!el.isConnected || a !== active()) return;
  attachment = { key: r.fileKey, name: file.name };
  el.innerHTML = `<p>${t("File only · rows or pages", "الملف فقط · صفوف أو صفحات")} · ${num(r.count)}</p>${r.values ? rows(r.values, Object.keys(r.values)) : ""}<pre dir="auto">${esc(r.preview)}</pre>${r.values ? btn("attach", t("Ask about these figures", "اسأل عن الأرقام"), "", "primary") : t("No unambiguous totals found.", "لم نجد إجماليات واضحة.")}${btn("document", t("Discard", "حذف"), "Trash2")}`;
}
