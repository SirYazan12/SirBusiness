// Real browser and Ollama. Only disposable, cloud-disabled demos.
const { chromium } = require("playwright"),
  assert = require("node:assert/strict"),
  fs = require("node:fs");
(async () => {
  const base = process.env.SIR_URL;
  assert.equal(base, "http://127.0.0.1:18765");
  assert.ok(process.env.SIRBUSINESS_DEMO_DB?.startsWith("data/ui-"));
  assert.equal(process.env.SIRBUSINESS_CLOUD_DISABLED, "1");
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const p = await browser.newPage({ viewport: { width: 1300, height: 970 } });
    const errors = [],
      out = [];
    p.on("pageerror", (e) => errors.push(e.message));
    const click = (a) =>
      p
        .locator('[data-act="' + a + '"]:visible')
        .first()
        .click();
    await p.goto(base);
    await p.waitForSelector(".card");
    const shot = async (name) => {
      await p.evaluate(() => document.fonts.ready);
      await p.waitForTimeout(750);
      assert.ok(
        await p.evaluate(() => document.body.scrollWidth <= innerWidth),
      );
      await p.screenshot({ path: "screens/v14-" + name + ".png" });
    };
    await shot("dashboard");
    await click("language");
    await p.setViewportSize({ width: 390, height: 844 });
    await shot("arabic");
    assert.equal(await p.locator("html").getAttribute("dir"), "rtl");
    await click("theme");
    await p.setViewportSize({ width: 1440, height: 1250 });
    await shot("dark");
    await click("theme");
    await click("language");
    await click("mode");
    await click("set:entrepreneur");
    await click("go:sim");
    await shot("simulation");
    await click("go:studio");
    await shot("studio");
    await click("mode");
    await click("set:professional");
    await click("go:ai");
    const ask = async (text, check) => {
      const pending = p.waitForResponse(
        (r) => r.url().includes("/conversation?"),
        { timeout: 92000 },
      );
      if (text) {
        await p.fill("#ask textarea", text);
        await p.click("#ask [type=submit]");
      } else await click("resetSimulation");
      const res = await pending;
      assert.equal(res.request().postDataJSON().provider, "local");
      const response = JSON.parse((await res.text()).trim().split("\n").at(-1));
      await p.locator("#ask").waitFor();
      const body = await p.locator(".answer").last().innerText();
      const pass =
        check(response) &&
        response.provider === "8b" &&
        !/undefined|NaN|\[object Object\]/.test(body) &&
        (await p.evaluate(() => document.body.scrollWidth <= innerWidth));
      out.push({
        tool: response.tool,
        source: response.source,
        ms: response.ms,
        provider: response.provider,
        pass,
      });
      console.log(
        out.at(-1),
        response.months,
        response.clarify,
        response.fallback,
      );
      if (!pass) console.log(body.slice(0, 240));
      assert.ok(pass);
    };
    const forecast = (r) =>
      r.months === 3 &&
      ["low", "base", "high"].every((k) => r.projection[k]?.length === 3);
    await ask(
      "Give me a three-month forecast with baseline, optimistic and pessimistic scenarios.",
      forecast,
    );
    const align = async () => {
      await p
        .locator(".answer")
        .last()
        .evaluate((el) => {
          const box = el.closest(".chat");
          box.scrollTop +=
            el.getBoundingClientRect().top - box.getBoundingClientRect().top;
          window.scrollTo(0, 0);
        });
      await p.waitForTimeout(350);
    };
    await align();
    await shot("assistant");
    await click("fresh");
    await ask(
      "How can I reach a monthly profit target of 50000?",
      (r) => r.checkpoints?.[3] === 1694300,
    );
    await align();
    await p.locator(".answer details[open] > summary").last().click();
    await align();
    assert.match(await p.locator(".milestones").innerText(), /8,471\.50/);
    await shot("goal");
    await ask(
      "What should I improve first?",
      (r) => r.planningContext?.actualGap === 1694300,
    );
    await click("fresh");
    await ask(
      "Stress test a 30% revenue drop for six months with unchanged expenses",
      (r) => r.projection?.stress?.length === 6 && r.values.cash === 43211860,
    );
    await click("fresh");
    await click("language");
    await click("theme");
    await ask(
      "توقع لي الإيرادات والمصروفات وصافي الربح للأشهر الثلاثة القادمة، واعرض سيناريو متفائل وواقعي ومتشائم.",
      forecast,
    );
    await align();
    await shot("forecast-ar");
    await p.setViewportSize({ width: 390, height: 844 });
    await align();
    await p
      .locator(".answer")
      .last()
      .evaluate((el) => el.scrollIntoView({ block: "start" }));
    await shot("mobile-ar");
    await p.locator(".answer details summary").last().click();
    assert.ok(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
    fs.writeFileSync(
      "portfolio/v14-browser.json",
      JSON.stringify(out, null, 2) + "\n",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
