const { chromium } = require("playwright");
const fs = require("node:fs");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.HEADLESS_CHROME });
  try {
    const url = "http://127.0.0.1:" + (process.env.PILOT_PORT || 19080);
    const context = await browser.newContext({
      httpCredentials: {
        username: "river",
        password: fs.readFileSync(".local/users/river", "utf8").trim(),
        origin: url,
      },
    });
    await context.route("**/*", (r) =>
      new URL(r.request().url()).origin === url ? r.continue() : r.abort(),
    );
    await context.addInitScript(() => {
      window.blockedStyles = [];
      document.addEventListener("securitypolicyviolation", (event) => {
        if (/^(style|font)-src/.test(event.violatedDirective)) {
          window.blockedStyles.push(event.violatedDirective);
        }
      });
    });
    const page = await context.newPage();
    page.setDefaultTimeout(9000);
    page.on("response", (r) => {
      if (r.status() >= 400) console.log(r.status(), new URL(r.url()).pathname);
    });
    page.on("pageerror", (e) => console.log(e.message.slice(0, 120)));
    await page.goto(url);
    const link = page.getByRole("link", { name: "Logan terrain" });
    await link.waitFor();
    assert.equal(await page.getByText("ciroh fixture").count(), 0);
    await page.evaluate(async () => {
      await document.fonts.ready;
      if (![...document.fonts].some((f) => f.family === "Inter" && f.status === "loaded")) {
        throw new Error("Local text font did not load");
      }
      for (const file of ["orcid.logo.icon.svg", "researchgate.png", "researcherID.png", "google-scholar.svg"]) {
        const icon = new Image();
        icon.src = "/static/static/img/" + file;
        await icon.decode();
      }
    });
    assert.deepEqual(await page.evaluate(() => window.blockedStyles), []);
    const tab = context.waitForEvent("page");
    await link.click();
    const landing = await tab;
    landing.setDefaultTimeout(6500);
    landing.on("pageerror", (e) => console.log(e.message.slice(0, 150)));
    await landing.getByRole("heading", { name: "Logan terrain" }).waitFor();
    await landing.locator("summary").filter({ hasText: "logan.tif" }).first().click();
    await landing.getByText("Band 1", { exact: true }).first().waitFor();
    await landing
      .getByText(/EPSG:26912/)
      .first()
      .waitFor();
    assert.equal(
      await landing
        .locator(".file-facts code")
        .innerText()
        .then((s) => s.length),
      64,
    );
    const button = (name) => landing.getByRole("button", { name });
    for (const title of ["Edited Logan terrain", "Logan terrain"]) {
      await button(/edit metadata/i).click();
      const input = landing.getByLabel(/name or title/i).first();
      await input.fill(title);
      const accepted = landing.waitForResponse(
        (r) => r.request().method() === "PUT" && r.url().endsWith("user_metadata.json"),
      );
      await button(/save metadata/i).click();
      assert.equal((await accepted).status(), 202);
      await landing.getByRole("heading", { name: title, exact: true }).waitFor();
      await landing.reload();
      await landing.getByRole("heading", { name: title, exact: true }).waitFor();
    }
    const upload = landing.waitForResponse(
      (r) => r.request().method() === "PUT" && r.url().endsWith("/browser.txt"),
    );
    await landing
      .locator("input[type=file]")
      .first()
      .setInputFiles({ name: "browser.txt", mimeType: "text/plain", buffer: Buffer.from("local fixture") });
    assert.equal((await upload).status(), 202);
    await landing.getByText("browser.txt", { exact: true }).first().waitFor();
    await landing.getByText("browser.txt", { exact: true }).first().click({ button: "right" });
    const downloaded = landing.waitForEvent("download");
    await landing.getByText("Download", { exact: true }).last().click();
    assert.equal(fs.readFileSync(await (await downloaded).path(), "utf8"), "local fixture");
    assert.deepEqual(await landing.evaluate(() => window.blockedStyles), []);
    console.log("PASS edit/save/reload, upload, inventory and explorer download");
    console.log("PASS Vue Discover → resource → extracted raster");
  } finally {
    await browser.close();
  }
})();
