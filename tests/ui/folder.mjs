import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const origin = "http://127.0.0.1:" + process.env.REPO_PORT;
const id = process.argv[2];
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const page = await browser.newPage({
  httpCredentials: { username: "asdf", password: "asdf", origin },
});
page.setDefaultTimeout(8000);
const tree = page.locator("#fileExplorer .v-treeview");
const row = (s) => tree.getByText(s, { exact: true }).first();
const calls = [];
page.on("request", (r) => {
  if (r.method() === "POST" && r.url().includes("/files/")) calls.push(r.url());
});
page.on("pageerror", (e) => console.log("Error", e.message));
try {
  await page.goto(origin + "/api/session?require=true");
  await page.goto(origin + "/resource-v2/" + id);
  const rename = async (from, to, how) => {
    await row(from).click({ button: "right" });
    await page.getByText("Rename", { exact: true }).first().click();
    const input = page.getByRole("textbox", { name: "New name" });
    await input.fill(to);
    if (how === "Save")
      await page.getByRole("button", { name: "Save", exact: true }).click();
    else await input.press(how);
    await input.waitFor({ state: "hidden" });
    if (how === "Escape") {
      await row(from).waitFor();
      assert.equal(calls.length, 0);
      return;
    }
    await row(to).waitFor();
    await page.waitForTimeout(1600);
    await page.reload();
    await row(to).waitFor();
    assert.equal(await row(from).count(), 0);
  };
  await rename("survey", "ignored", "Escape");
  await rename("survey", "revised", "Enter");
  await rename("revised", "final", "Save");
  assert.equal(calls.length, 4);
  console.log("PASS nested folder rename and reload");
} finally {
  console.log("Transfers", calls.length);
  await page.screenshot({ path: "/tmp/hsacl-folder.png" });
  await browser.close();
}
