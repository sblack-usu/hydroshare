import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const base = "http://127.0.0.1:" + (process.env.REPO_PORT || 19190);
const bobKey = readFileSync(".env", "utf8").match(/^BOB=(.+)$/m)[1];
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const errors = [];
async function open(username, password) {
  const p = await browser.newPage({
    httpCredentials: { username, password, origin: base, send: "always" },
    viewport: { width: 1350, height: 945 },
  });
  p.setDefaultTimeout(16000);
  p.on("pageerror", (e) => {
    errors.push(e.message);
    console.log(e.message);
  });
  p.on("response", (r) => {
    if (r.status() >= 500) console.log(r.status(), r.url());
  });
  await p.goto(base + "/api/session?require=true");
  return p;
}
const a = await open("asdf", "asdf"),
  b = await open("bob", bobKey);
const btn = (name, p = a) => p.getByRole("button", { name, exact: true });
const shot = (p, name) => p.screenshot({ path: "/tmp/hsacl-" + name + ".png" });
const title = "Survey " + Date.now();
const goto = async (p) => {
  await p.goto(base + "/collaborate/");
  await btn("Find Groups", p).waitFor();
};
const find = async (p) => {
  await goto(p);
  await btn("Find Groups", p).click();
  await p.getByRole("textbox", { name: "Search groups" }).fill(title);
  await p
    .locator(".v-dialog .v-list-item-title")
    .getByText(title, { exact: true })
    .or(p.locator(".v-dialog .v-list-item-title").filter({ hasText: title }))
    .first()
    .click();
};
try {
  await goto(a);
  await btn("Create Group").click();
  await a.getByLabel("Group Name").fill(title);
  await a.getByLabel("About this group").fill("Watershed measurements");
  await a.getByText(/Discoverable ·/).click();
  await btn("Create").click();
  await btn("Edit group").waitFor();
  await find(b);
  await b.getByText(/Membership is visible only/).waitFor();
  await btn("Request to join", b).click();
  await btn("Withdraw", b).waitFor();
  await find(a);
  await btn("Accept").click();
  const row = a.locator(".v-dialog tr").filter({ hasText: "bob" });
  await row.getByText("Change role").click();
  await a.locator(".v-menu").getByText("Manager", { exact: true }).click();
  await row.getByText("Manager", { exact: true }).waitFor();
  await shot(a, "g-owner");
  await find(b);
  await btn("Leave group", b).waitFor();
  assert.equal(await btn("Invite People", b).count(), 0);
  b.once("dialog", (d) => d.accept());
  await btn("Leave group", b).click();
  await b.getByRole("textbox", { name: "Search groups" }).waitFor();
  await find(a);
  await a.getByLabel("Local user", { exact: true }).first().fill("bob");
  await a.locator(".v-menu").getByText("bob", { exact: true }).click();
  await btn("Invite People").click();
  await btn("Withdraw").waitFor();
  await find(b);
  await btn("Accept", b).click();
  await btn("Leave group", b).waitFor();
  await find(a);
  a.once("dialog", (d) => d.accept());
  await row.getByText("Remove").click();
  await row.waitFor({ state: "hidden" });
  assert.deepEqual(errors, []);
  console.log(
    "PASS group creation, discovery, application, approval, manager, leave, invite, accept, remove",
  );
} finally {
  await shot(a, "g-last");
  await shot(b, "g-bob");
  await browser.close();
}
