// Isolated Compose fixture only. Use fixture.sh to generate .local/logan.tif.
const { chromium } = require("playwright");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { randomUUID } = require("node:crypto");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.HEADLESS_CHROME,
  });
  const url = "http://127.0.0.1:" + (process.env.PILOT_PORT || 19080);
  const context = (username) =>
    browser.newContext({
      httpCredentials: {
        username,
        password: fs.readFileSync(".local/users/" + username, "utf8").trim(),
        origin: url,
      },
    });
  try {
    const own = await context("river"),
      other = await context("ciroh");
    const page = await own.newPage();
    page.setDefaultTimeout(12500);
    const unexpected = [];
    await own.route("**/*", (route) => {
      if (new URL(route.request().url()).origin === url)
        return route.continue();
      unexpected.push(new URL(route.request().url()).origin);
      return route.abort();
    });
    const title = "Private catchment " + randomUUID().slice(0, 8);
    const button = (name) => page.getByRole("button", { name, exact: true });
    await page.goto(url + "/my-resources");
    await button("New resource").click();
    await page.getByLabel("Resource title").fill(title);
    await button("Create resource").click();
    await page.getByRole("heading", { name: title }).waitFor();
    const rid = new URL(page.url()).pathname.split("/").pop();
    assert.match(rid, /^local\.drafts\.river\.[a-f0-9]{32}$/);
    const replay = (name, origin = url) =>
      own.request.post(url + "/api/resources", {
        headers: {
          Origin: origin,
          "X-Pilot-Write": "1",
          "Idempotency-Key": rid.split(".").pop(),
        },
        data: { name },
      });
    assert.equal((await replay(title, "http://localhost:1234")).status(), 403);
    assert.equal((await replay(" ")).status(), 400);
    assert.equal((await replay(title)).status(), 202);
    assert.equal((await replay(title + " changed")).status(), 409);
    const doc = async () =>
      (await own.request.get(url + "/api/resources/" + rid)).json();
    const guid = (await doc())["@id"];
    assert.match(guid, /^urn:uuid:[0-9a-f-]{36}$/);
    await button("Edit metadata").click();
    await page
      .getByLabel(/name or title/i)
      .first()
      .fill(title + " edited");
    await button("Save metadata").click();
    await page.getByRole("heading", { name: title + " edited" }).waitFor();
    await page.reload();
    await page.getByRole("heading", { name: title + " edited" }).waitFor();
    assert.equal((await doc())["@id"], guid);
    const upload = page.waitForResponse(
      (r) => r.request().method() === "PUT" && r.url().endsWith("logan.tif"),
    );
    await page.locator("input[type=file]").setInputFiles(".local/logan.tif");
    assert.equal((await upload).status(), 202);
    await page
      .locator("summary")
      .filter({ hasText: "logan.tif" })
      .first()
      .click();
    await page
      .getByText(/EPSG:26912/)
      .first()
      .waitFor();
    const file = "/s3/" + rid + "/data/contents/logan.tif";
    assert.deepEqual(
      await (await own.request.get(url + file)).body(),
      fs.readFileSync(".local/logan.tif"),
    );
    for (const route of [
      file,
      "/api/resources/" + rid,
      "/api/resources/" + rid + "/files",
      "/s3/" + rid + "/.hsmetadata/user_metadata.json",
    ]) {
      assert.equal((await other.request.get(url + route)).status(), 404);
    }
    for (const route of [
      "/api/my-resources?local=true",
      "/hsapi/discovery-atlas/search",
    ]) {
      assert.equal((await other.request.get(url + route)).status(), 200);
      assert.ok(
        !(await (await other.request.get(url + route)).text()).includes(rid),
      );
    }
    await page.goto(url + "/my-resources");
    await page.getByRole("link", { name: title + " edited" }).waitFor();
    await page.goto(url + "/");
    await page.getByRole("link", { name: title + " edited" }).waitFor();
    assert.deepEqual(unexpected, []);
    console.log(
      "PASS create → schema edit/reload → raster upload/extract/read → My Resources + Discover → cross-owner denial",
    );
  } finally {
    await browser.close();
  }
})();
