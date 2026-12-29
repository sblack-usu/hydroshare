const { chromium } = require("playwright"),
  assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.HEADLESS_CHROME,
  });
  const url = "http://127.0.0.1:19368";
  try {
    const c = await browser.newContext({
      viewport: { width: 1480, height: 980 },
    });
    const page = await c.newPage();
    page.setDefaultTimeout(16000);
    await c.route("**/*", (r) =>
      new URL(r.request().url()).origin === url ? r.continue() : r.abort(),
    );
    assert.ok((await c.request.get(url + "/api/session")).status() === 401);
    const rid = "e".repeat(32),
      path = "/pilot-resources/" + rid + "/register";
    page.on("pageerror", (e) => console.log("error", e.message.slice(0, 120)));

    await page.goto(url);
    await page.getByText("Sign in with HydroShare").click();
    await page.getByText("Logan River watershed observations").waitFor();
    await page.screenshot({ path: ".local/owned.png" });
    const row = page
      .getByRole("row")
      .filter({ hasText: "Logan River watershed" });
    assert.equal(
      await page
        .getByRole("row")
        .filter({ hasText: "Public example" })
        .getByText("Add to Pilot")
        .count(),
      0,
    );
    const btn = row.getByText("Add to Pilot");
    const reg = (key, origin = url) =>
      c.request.post(url + "/pilot-resources/" + key + "/register", {
        headers: { Origin: origin, "X-Pilot-Register": key },
      });
    for (const [key, origin] of [
      [rid, "http://localhost:1234"],
      ["f".repeat(32), url],
      ["9".repeat(32), url],
    ])
      assert.equal((await reg(key, origin)).status(), 403);
    assert.equal(await btn.count(), 1);
    {
      page.once("dialog", (d) => d.dismiss());
      await btn.click();
      assert.equal(
        (await (await c.request.get(url + "/api/resources/" + rid)).json())
          .pilotRegistered,
        false,
      );
      page.once("dialog", (d) => d.accept());
      const response = page.waitForResponse((r) => r.url() === url + path);
      await btn.click();
      assert.equal((await response).status(), 202);
    }
    await row.getByText("Registered", { exact: true }).waitFor();
    assert.equal((await reg(rid)).status(), 412);
    await page.reload();
    await row.getByText("Registered", { exact: true }).waitFor();
    await row.getByRole("link").click();
    await page.locator("#app-toc").waitFor();
    await page.locator("#details").waitFor();
    await page.locator("#additional").getByText("Logan 12").waitFor();
    await page
      .locator(".file-facts summary")
      .filter({ hasText: "logan.tif" })
      .first()
      .click();
    await page
      .getByText(/EPSG:26912/)
      .first()
      .waitFor();
    assert.equal(await page.getByText("Upload file").count(), 0);
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(400);
    await page.screenshot({ path: ".local/beta-view.png" });
    await page.setViewportSize({ width: 400, height: 850 });
    await page.waitForTimeout(400);
    assert.ok(
      await page.evaluate(
        () =>
          innerWidth >= document.body.scrollWidth &&
          document.querySelector(".mobile-toc").getBoundingClientRect().height >
            0,
      ),
    );
    await page.screenshot({ path: ".local/mobile.png" });
    await page.setViewportSize({ width: 1420, height: 900 });
    await page.getByRole("button", { name: /edit metadata/i }).click();
    await page
      .getByLabel(/name or title/i)
      .first()
      .waitFor();
    await page.screenshot({ path: ".local/edit.png" });
    await page.getByRole("button", { name: "Back" }).click();
    const endpoint = url + "/api/resources/" + rid;
    const before = await (await c.request.get(endpoint)).json();
    const title = "Logan River watershed observations revised";
    const desc = "An abstract for the synthetic survey.";
    await page.getByRole("button", { name: /edit metadata/i }).click();
    await page
      .getByLabel(/name or title/i)
      .first()
      .fill(title);
    await page
      .getByLabel(/description or abstract/i)
      .first()
      .fill(desc);
    const save = page.waitForResponse((r) => r.request().method() === "PUT");
    await page
      .getByRole("button", { name: "Save metadata", exact: true })
      .click();
    assert.equal((await save).status(), 202);
    await page.getByRole("heading", { name: title }).waitFor();
    await page.reload();
    await page.getByText(desc).first().waitFor();
    const after = await (await c.request.get(endpoint)).json();
    for (const key of [
      "creator",
      "funding",
      "license",
      "spatialCoverage",
      "keywords",
      "additionalProperty",
      "hasPart",
      "relation",
    ]) {
      assert.deepEqual(after[key], before[key], key);
    }
    await page.getByRole("link", { name: "Discover", exact: true }).click();
    await page.getByRole("link", { name: /Logan River watershed/ }).waitFor();
    await page.getByRole("link", { name: "My Resources", exact: true }).click();
    await page.getByRole("tab", { name: "Pilot resources" }).click();
    await page.getByRole("button", { name: "New resource" }).click();
    await page.getByLabel("Resource title").fill("My isolated draft");
    await page.getByRole("button", { name: "Create resource" }).click();
    await page.getByRole("heading", { name: "My isolated draft" }).waitFor();
    await page.getByRole("button", { name: "Upload file" }).waitFor();
    await page.locator("input[type=file]").setInputFiles(".local/logan.tif");
    await page
      .locator("summary")
      .filter({ hasText: "logan.tif" })
      .first()
      .waitFor();
    console.log(
      "PASS mock OAuth → owned → cancel → add → reload → extracted metadata + sidebar/TOC → edit/cancel → Discover → local creation + upload",
    );
  } finally {
    await browser.close();
  }
})();
