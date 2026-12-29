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
const row = (name) => a.locator(".access-table tr").filter({ hasText: name });
const title = "Sharing " + Date.now();
const record = (p) => p.getByRole("link", { name: title });
async function add(name) {
  const input = a
    .locator(".manage-access-card .v-autocomplete input[placeholder]")
    .first();
  await input.fill(name);
  await a.getByRole("option", { name, exact: true }).click();
  await btn("Add").click();
  await row(name).waitFor();
}
async function change(name, access) {
  await row(name).locator(".role-btn").click();
  await a
    .locator(".v-menu .v-list-item-title")
    .getByText(access, { exact: true })
    .first()
    .click({ timeout: 800 })
    .catch(() =>
      a
        .locator(".v-menu .v-list-item-title")
        .filter({ hasText: access })
        .first()
        .click(),
    );
  await row(name).locator(".role-btn").filter({ hasText: access }).waitFor();
}
async function remove(name) {
  await row(name).getByTitle("Remove").click();
  await row(name).waitFor({ state: "detached" });
}
try {
  const res = await a.request.post(base + "/api/resources", {
    data: { name: title, creator: [{ name: "Local owner" }] },
  });
  assert.equal(res.status(), 202);
  const { id } = await res.json();
  const link = base + "/resource-v2/" + id;
  const sharing = base + "/api/resources/" + id + "/access/?include_targets=true";
  assert.equal((await b.request.get(sharing)).status(), 403);
  await b.goto(link);
  await b.getByText(/does not exist or your account/).waitFor();
  assert.equal(await btn("Manage access", b).count(), 0);
  await b.goto(base + "/my-resources/");
  await b.getByText("Shared with me", { exact: false }).first().waitFor();
  assert.equal(await record(b).count(), 0);
  await a.goto(link);
  await btn("Manage access").click();
  await row("asdf").waitFor();
  assert.equal(await row("asdf").getByTitle("Remove").count(), 0);
  await shot(a, "dialog");
  await add("bob");
  await record(b).waitFor();
  const shared = b.locator("tr").filter({ hasText: title });
  await shared.getByText("Viewer", { exact: true }).first().waitFor();
  await change("bob", "Can edit");
  await shared.getByText("Editor", { exact: true }).first().waitFor();
  await shot(b, "my");
  const c = await open("bob", bobKey);
  await c.goto(base + "/collaborate/");
  await btn("Users", c).click();
  await record(c).waitFor();
  await b.getByText("Editor", { exact: true }).first().click();
  await record(b).waitFor({ state: "hidden" });
  await b.getByText("Editor", { exact: true }).first().click();
  await record(b).waitFor();
  assert.equal(
    (
      await b.request.post(
        base + "/api/resources/" + id + "/share/owner/user/bob/",
      )
    ).status(),
    403,
  );
  await change("bob", "Is owner");
  await shared.getByText("Owner", { exact: true }).first().waitFor();
  await remove("bob");
  await record(b).waitFor({ state: "hidden" });
  await record(c).waitFor({ state: "hidden" });
  await c.close();
  await btn("Groups").click();
  await add("researchers");
  assert.equal(await row("researchers").getByText("You").count(), 0);
  await record(b).waitFor();
  await b.getByRole("link", { name: "Collaborate" }).click();
  await record(b).waitFor();
  await b.getByText("Members", { exact: true }).waitFor();
  await record(b).waitFor();
  await shot(b, "group");
  await change("researchers", "Can edit");
  await shared.getByText("Editor", { exact: true }).first().waitFor();
  await shot(a, "grant");
  await remove("researchers");
  await record(b).waitFor({ state: "hidden" });
  assert.equal((await b.request.get(sharing)).status(), 403);
  assert.equal(
    (await b.request.get(base + "/api/resources/" + id + "/metadata")).status(),
    403,
  );
  assert.deepEqual(errors, []);
  console.log(
    "PASS",
    base,
    id,
    "owner, direct and group changes, filters, unrelated access, revocation",
  );
} finally {
  await shot(a, "a");
  await shot(b, "b");
  await browser.close();
}
