import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const base = "http://127.0.0.1:" + (process.env.REPO_PORT || 19190);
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
try {
  await p.goto(base + "/api/session?require=true");
  const id = (
    await (
      await p.request.post(base + "/api/resources", {
        data: { name: "Batch " + Date.now() },
      })
    ).json()
  ).id;
  console.log("Resource", id);
  const root = base + "/api/resources/" + id + "/files/";
  for (const name of ["a.txt", "b.txt", "c.txt", "d.txt"]) {
    assert.equal(
      (await p.request.put(root + name, { data: Buffer.from(name) })).status(),
      202,
    );
  }
  await p.waitForTimeout(1600);
  await p.goto(base + "/resource-v2/" + id);
  const list = p.locator("#fileExplorer .v-treeview");
  const selected = async (n) =>
    await p
      .getByText(new RegExp("^" + n + " selected"))
      .first()
      .waitFor({ timeout: 2500 });
  await tree("d.txt").waitFor();
  const names = await list.locator(".item-name").allTextContents();
  console.log(names);
  const click = (i, ...modifiers) => tree(names[i].trim()).click({ modifiers });
  await click(0);
  await selected(1);
  await click(2, "Meta");
  await selected(2);
  await click(2, "Meta");
  await selected(1);
  await click(0);
  await click(3, "Shift");
  await selected(4);
  await p.keyboard.press("Escape");
  await selected(0);
  await p.keyboard.press("Space");
  await selected(1);
  await click(1);
  await selected(1);
  await tree(names[3].trim()).dispatchEvent("click", { ctrlKey: true });
  await selected(2);
  const transfer = async (action, folder) => {
    await btn(action).click();
    await p.getByLabel("Destination folder").fill(folder);
    await btn("Confirm").click();
    for (const index of [1, 3])
      await file(folder + "/" + names[index].trim()).waitFor();
    await p.waitForTimeout(900);
  };
  await transfer("Copy", "archive");
  await click(1);
  await click(3, "Meta");
  await transfer("Move or rename", "nested");
  for (const [i, name] of names.map((x) => x.trim()).entries()) {
    const chosen = i === 1 || i === 3;
    for (const prefix of ["", "nested/", "archive/"]) {
      const r = await p.request.get(root + prefix + name);
      assert.equal(r.status(), Boolean(prefix) === chosen ? 200 : 404);
      if (r.ok()) assert.equal(await r.text(), name);
    }
  }
  await tree("nested").click();
  await tree("archive").click({ modifiers: ["Meta"] });
  await selected(2);
  await p.locator("#fileExplorer button:has(.mdi-delete)").first().click();
  await btn("Remove").click();
  await p.waitForTimeout(2600);
  for (const index of [1, 3])
    for (const path of ["archive/", "nested/"])
      assert.equal(
        (await p.request.get(root + path + names[index].trim())).status(),
        404,
      );
  assert.deepEqual(errors, []);
  console.log("PASS Meta, Ctrl, Shift, bulk copy, move and folder delete");
} finally {
  await shot("bulk");
  await browser.close();
}
