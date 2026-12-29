import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const base = "http://127.0.0.1:" + (process.env.REPO_PORT || 19440);
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const p = await browser.newPage({
  httpCredentials: { username: "asdf", password: "asdf", send: "always" },
  viewport: { width: 1350, height: 946 },
});
p.setDefaultTimeout(11000);
const btn = (name) => p.getByRole("button", { name, exact: true }).first();
const file = (name) =>
  p.locator(".file-detail summary").filter({ hasText: name });
const tree = (name) =>
  p
    .locator("#fileExplorer .v-treeview")
    .getByText(name, { exact: true })
    .filter({ visible: true })
    .first();
const errors = [];
p.on("pageerror", (e) => {
  errors.push(e.message);
  console.log(e.message);
});
p.on("response", (r) => {
  if (r.status() >= 400) console.log(r.status(), r.url());
});
const shot = (name) => p.screenshot({ path: "/tmp/hsacl-" + name + ".png" });
assert.ok(process.env.COMPOSE_PROJECT_NAME.startsWith("hs-compat-lab-"))
const wide=process.argv[2]
try{
 await p.goto(base+"/api/session?require=true")
  if (wide) {
    await p.goto(base + "/resource-v2/" + wide);
    await btn("wide").click();
    await tree("row_0099.csv").click();
    await btn("Load more").click();
    await tree("row_0101.csv").click({ modifiers: ["Shift"] });
    await p
      .getByText(/^3 selected/)
      .first()
      .waitFor();
    await tree("row_0100.csv").click({ modifiers: ["Meta"] });
    await p
      .getByText(/^2 selected/)
      .first()
      .waitFor();
    await btn("Copy").click();
    const dest = "snapshot" + Date.now();
    await p.getByLabel("Destination folder").fill(dest);
    await btn("Confirm").click();
    await p
      .getByText(/^0 selected/)
      .first()
      .waitFor();
    await btn("Up").click();
    await btn(dest).waitFor();
    const root = base + "/api/resources/" + wide;
    const copied = await (
      await p.request.get(root + "/directory?folder=" + dest)
    ).json();
    assert.deepEqual(
      copied.items.map((x) => x.name),
      ["row_0099.csv", "row_0101.csv"].map((x) => dest + "/" + x),
    );
    for (const row of copied.items)
      assert.deepEqual(
        await (await p.request.get(root + "/files/" + row.name)).body(),
        await (
          await p.request.get(root + "/files/" + row.name.replace(dest, "wide"))
        ).body(),
      );
    console.log("Shift across pages, Meta toggle and exact byte copy passed");
  }
  assert.deepEqual(errors, []);
} catch (e) {
  console.log((await p.locator("body").innerText()).slice(0, 700));
  throw e;
} finally {
  await browser.close();
}
