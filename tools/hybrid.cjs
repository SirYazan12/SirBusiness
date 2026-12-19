const { chromium } = require("playwright"),
  assert = require("node:assert/strict"),
  fs = require("node:fs");
(async () => {
  const base = process.env.SIR_URL;
  assert.ok(
    base === "http://127.0.0.1:18765" &&
      process.env.SIRBUSINESS_DEMO_DB.startsWith("data/ui-"),
  );
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const p = await browser.newPage({ viewport: { width: 1320, height: 970 } });
    const errors = [],
      out = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.setDefaultTimeout(8000);
    const click = (a) =>
      p
        .locator('[data-act="' + a + '"]:visible')
        .first()
        .click();
    await p.goto(base);
    await p.waitForSelector(".card");
    await click("go:ai");
    await click("providers");
    await p.getByText("Allow Auto").waitFor();
    assert.equal(
      await p.locator('[data-act="chooseAI:cloud"]').isDisabled(),
      true,
    );
    await click("chooseAI:local");
    // Simulate a stale cloud badge. The fixture server has cloud disabled.
    assert.equal(process.env.SIRBUSINESS_CLOUD_DISABLED, "1");
    const status = await (
      await p.request.get(base + "/api/local/model/status")
    ).json();
    status.cloud.state = "ready";
    await p.route("**/api/local/model/status", (route) =>
      route.fulfill({ json: status }),
    );
    for (const mode of ["auto", "cloud"]) {
      await click("providers");
      await click("chooseAI:" + mode);
      await p.fill("#ask textarea", "Net profit");
      const response = p.waitForResponse((r) =>
        r.url().includes("/conversation?"),
      );
      await p.click("#ask [type=submit]");
      const res = await response;
      assert.equal(res.request().postDataJSON().provider, mode);
      assert.equal(res.request().postDataJSON().consent, true);
      const r = JSON.parse((await res.text()).trim().split("\n").at(-1));
      assert.equal(r.fallback, "missing");
      assert.equal(r.provider, "8b");
      await p.locator(".notice").last().waitFor();
      await click("providers");
      await click("chooseAI:local");
      await click("fresh");
    }
    await p.unrouteAll({ behavior: "wait" });
    await click("language");
    const list = fs
      .readFileSync("HYBRID_BRIEF.md", "utf8")
      .split("### Direct Financial Questions")[1]
      .split("Also create")[0]
      .split(/\r?\n/)
      .filter((x) => x.startsWith("- "))
      .map((x) => x.slice(2));
    assert.equal(list.length, 17);
    const checks = [
      (r) => r.perHundred === 3276,
      (r) => r.expenseRatio === 67.24,
      (r) =>
        r.comparison?.profit.delta === 578800 &&
        r.comparison.profit.growth === 21.23,
      (r) => r.runway?.required === 20355300,
      (r) =>
        r.expenseDelta === 659200 &&
        r.categories.reduce((a, c) => a + c.delta, 0) === 659200,
      (r) => r.scenario?.profit === 4819320,
      (r) => r.scenario?.profit === 5294277,
      (r) => r.scenario?.profit === 4714056 && r.hold,
      (r) => r.before === 4714056 && Object.keys(r.active).length === 0,
      (r) => r.tools.includes("decisions"),
      (r) => r.gap === 1694300,
      (r) => r.tools.includes("branch") && r.decisionFacts?.cash === 41541100,
      (r) =>
        r.projection?.base[0].period === "2026-12" &&
        r.values.profit === 3231333,
      (r) => r.projection?.low.length === 3 && r.projection.high.length === 3,
      (r) =>
        r.projection?.stress?.length === 6 &&
        r.projection.stress[5].cash === 43211860,
      (r) => r.clarify === "customers",
      (r) =>
        r.claim === 8000000 &&
        r.values.profit === 3305700 &&
        r.values.margin === 32.76,
    ];
    for (let i = 0; i < list.length; i++) {
      if (![6, 7, 8].includes(i)) await click("fresh");
      if (i === 4) {
        await click("theme");
        await p.setViewportSize({ width: 390, height: 844 });
      }
      if (i === 11) {
        await p.setViewportSize({ width: 1320, height: 970 });
        await click("theme");
      }
      await p.fill("#ask textarea", list[i]);
      const wait = p.waitForResponse(
        (r) => r.url().includes("/conversation?"),
        { timeout: 70000 },
      );
      await p.click("#ask [type=submit]");
      const res = await wait;
      const r = JSON.parse((await res.text()).trim().split("\n").at(-1));
      await p.locator("#ask").waitFor({ timeout: 70000 });
      const answer = p.locator(".answer").last(),
        txt = await answer.innerText();
      const pass =
        Boolean(checks[i](r)) &&
        r.provider === "8b" &&
        !/undefined|NaN|\[object Object\]/.test(txt) &&
        (await p.evaluate(() => document.body.scrollWidth <= innerWidth));
      out.push({
        id: i + 1,
        pass,
        tool: r.tool,
        provider: r.provider,
        ms: r.ms,
        source: r.source,
      });
      console.log(i + 1, pass, r.provider, r.tool, r.ms);
      if (!pass) console.log(txt.slice(0, 180), r.rawTools);
      if ([7, 10, 13, 14].includes(i)) {
        await p.waitForTimeout(520);
        await p.screenshot({ path: "screens/hybrid-" + (i + 1) + ".png" });
      }
    }
    fs.writeFileSync(
      "portfolio/hybrid-browser.json",
      JSON.stringify(out, null, 2),
    );
    assert.deepEqual(errors, []);
    assert.equal(out.filter((x) => x.pass).length, 17);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
