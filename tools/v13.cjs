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
      console.log(out.at(-1));
      assert.ok(pass);
    };
    await ask(
      "Increase prices by 10%, reduce total expenses by 5%, and maintain sales volume.",
      (r) => r.scenario?.profit === 4654035,
    );
    await ask(
      "Then reduce sales volume by 8%, while keeping the adjusted prices and total expenses unchanged.",
      (r) =>
        r.hold &&
        r.scenario?.profit === 3766045 &&
        r.scenario.expenses === 6445845,
    );
    await ask(
      null,
      (r) =>
        r.before === 3766045 &&
        r.actual === 3305700 &&
        Object.keys(r.active).length === 0,
    );
    await click("fresh");
    await ask(
      "My goal is to reduce total expenses by 15%. How much must I save?",
      (r) => r.objective?.gap === 1017765,
    );
    await click("fresh");
    await click("language");
    await click("theme");
    await p.setViewportSize({ width: 390, height: 844 });
    await ask(
      "ياخي كيف وضع مشروعي الشهر هذا؟",
      (r) =>
        r.values?.profit === 3305700 && r.comparison?.profit.delta === 578800,
    );
    await p.locator(".takeaway").last().waitFor();
    await p.waitForTimeout(450);
    await p.screenshot({ path: "screens/v13-review-ar.png" });
    await click("fresh");
    await ask(
      "هدفي الوصول إلى هامش ربح صافٍ قدره ٤٠٪، ما الفجوة؟",
      (r) => r.objective?.target === 4036320,
    );
    assert.deepEqual(errors, []);
    fs.writeFileSync(
      "portfolio/v13-browser.json",
      JSON.stringify(out, null, 2) + "\n",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
