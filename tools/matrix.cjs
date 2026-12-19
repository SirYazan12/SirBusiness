const assert = require("node:assert/strict");
module.exports = async (p, base) => {
  const sizes = [
    [320, 700],
    [390, 844],
    [768, 1024],
    [1024, 768],
    [1366, 768],
    [1920, 1080],
  ];
  const results = [];
  await p.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of sizes) {
    await p.setViewportSize({ width, height });
    for (const ar of [false, true]) {
      const theme = (width % 3 === 0) === ar ? "dark" : "light";
      await p.evaluate(
        (prefs) => localStorage.setItem("sir", JSON.stringify(prefs)),
        {
          ar,
          theme,
          b: 1,
          period: "2026-11",
          mode: "professional",
          digits: ar ? "arab" : "latn",
        },
      );
      await p.goto(base);
      await p.waitForSelector(".card");
      assert.equal(
        await p.locator("html").getAttribute("dir"),
        ar ? "rtl" : "ltr",
      );
      for (const key of [
        "dashboard",
        "transactions",
        "cashflow",
        "budgets",
        "statements",
        "reports",
        "ai",
        "sim",
        "studio",
        "lab",
        "academy",
      ]) {
        if (key !== "dashboard") {
          if (
            (await p.locator("aside").isVisible()) &&
            (await p
              .locator("aside")
              .evaluate(
                (x) =>
                  x.getBoundingClientRect().right > 0 &&
                  x.getBoundingClientRect().left < innerWidth,
              ))
          )
            await p.locator('aside [data-act="go:' + key + '"]').click();
          else {
            await p.locator('[data-act="menu"]:visible').first().click();
            await p.locator('dialog [data-act="go:' + key + '"]').click();
          }
        }
        if (["sim", "studio", "lab"].includes(key)) {
          await p.click("#estimate [type=submit]");
          await p.locator("#result .projection").first().waitFor();
        }
        const metrics = await p.evaluate(() => ({
          overflow: document.documentElement.scrollWidth - innerWidth,
          active: document.querySelector("aside .nav.active")?.dataset.act,
          rendered: document.querySelector("#content").innerText.length,
          invalid: /undefined|NaN|\[object Object\]/.test(
            document.querySelector("#content").innerText,
          ),
        }));
        results.push({ width, height, ar, theme, key, ...metrics });
        if (
          metrics.overflow > 0 ||
          metrics.active !== "go:" + key ||
          metrics.invalid ||
          !metrics.rendered
        )
          console.log("Layout failed", results.at(-1));
      }
    }
  }
  require("node:fs").writeFileSync(
    "portfolio/layout-checks.json",
    JSON.stringify(results, null, 2),
  );
  assert.ok(
    results.every(
      (r) =>
        r.overflow <= 0 &&
        r.active === "go:" + r.key &&
        !r.invalid &&
        r.rendered,
    ),
  );
  console.log(results.length + " responsive route checks OK");
  await p.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  await p.context().setOffline(true);
  try {
    await p.goto(base);
    await p.getByText(/Start SirBusiness on this computer/).waitFor();
  } finally {
    await p.context().setOffline(false);
  }
  console.log("Offline notice OK");
};
