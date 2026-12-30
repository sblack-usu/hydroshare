import { spawnSync } from "node:child_process";
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const env = Object.fromEntries(
  readFileSync(".env", "utf8")
    .trim()
    .split("\n")
    .map((x) => x.split("=")),
);
const base = "http://127.0.0.1:19680";
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const page = await browser.newPage();
page.setDefaultTimeout(12000);
const api = page.request;
const session = async () => (await api.get(base + "/api/session")).json();
async function start() {
  await page.goto(base);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("http://localhost:19683/auth/**");
}
async function signin(username, pw) {
  await start();
  await page.locator("#username").fill(username);
  await page.locator("#password").fill(pw);
  await page.locator("#kc-login").click();
  await page.waitForLoadState("domcontentloaded");
}
async function signup(name, email, pw) {
  await start();
  await page.getByRole("link", { name: "Register" }).click();
  for (const [id, val] of Object.entries({
    username: name,
    email,
    firstName: "River",
    lastName: "Tester",
    password: pw,
    "password-confirm": pw,
  })) {
    await page.locator("#" + id).fill(val);
  }
  await page.locator("input[type=submit],button[type=submit]").first().click();
  await page.waitForLoadState("domcontentloaded");
}
async function logout() {
  await page.goto(base);
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await page.waitForURL(base + "/");
  await page.getByRole("button", { name: "Sign in", exact: true }).waitFor();
  assert.equal((await session()).signedIn, false);
}
const name = "observer" + Date.now(),
  email = name + "@river.example",
  pw = crypto.randomUUID();
async function changeEmail() {
  const server = "http://localhost:19683/auth";
  const reply = await fetch(
    server + "/realms/master/protocol/openid-connect/token",
    {
      method: "POST",
      body: new URLSearchParams({
        grant_type: "password",
        client_id: "admin-cli",
        username: "localadmin",
        password: env.KC_ADMIN_PASSWORD,
      }),
    },
  );
  assert.equal(reply.status, 200);
  const headers = {
    Authorization: "Bearer " + (await reply.json()).access_token,
    "Content-Type": "application/json",
  };
  const users = server + "/admin/realms/river/users";
  const [legacy] = await (
    await fetch(users + "?username=riverpilot&exact=true", { headers })
  ).json();
  assert.equal(legacy.username, "riverpilot");
  const newEmail = "new" + name + "@river.example";
  const update = await fetch(users + "/" + legacy.id, {
    method: "PUT",
    headers,
    body: JSON.stringify({ email: newEmail, emailVerified: true }),
  });
  assert.equal(update.status, 204);
  return newEmail;
}
async function verifyEmail() {
  const inbox = "http://127.0.0.1:19684/api/v1/";
  const messages = await (await fetch(inbox + "messages")).json();
  const message = messages.messages.find((x) => x.To[0].Address === email);
  assert.ok(message);
  const detail = await (await fetch(inbox + "message/" + message.ID)).json();
  const url = detail.Text.match(
    /http:\/\/localhost:19683\/auth\/realms\/river\/login-actions\/action-token\?[^\s<>]+/,
  )[0];
  await page.goto(url);
  await page.waitForURL(base + "/");
  assert.equal((await session()).username, name);
}
async function json(ctx, path, method = "GET", data) {
  const r = await ctx.fetch(base + "/api/" + path, { method, data });
  assert.ok(r.ok(), path + " " + r.status());
  return r.status() === 204 ? null : r.json();
}
async function waitFor(fn) {
  for (let i = 0; i < 50; i++) {
    if (await fn()) return;
    await new Promise((resolve) => setTimeout(resolve, 700));
  }
  throw Error("Timed out");
}
async function grants() {
  const other = await browser.newPage();
  await other.goto(base);
  await other.getByRole("button", { name: "Sign in", exact: true }).click();
  await other.locator("#username").fill("RiverPilot");
  await other.locator("#password").fill(env.LEGACY_PASSWORD);
  await other.locator("#kc-login").click();
  await other.waitForURL(base + "/");
  const legacy = other.request;
  const id = (await json(legacy, "session")).id;
  const group = (await json(legacy, "my-resources")).groups.find(
    (g) => g.name === "River Observers",
  );
  const uid = (await session()).id;
  const requests = "groups/" + group.id + "/requests";
  const pending = await json(legacy, requests, "POST", { invite: uid });
  await json(
    api,
    requests + "/" + pending.pending.find((x) => x.user === uid).id,
    "POST",
    { accept: true },
  );
  const rid = (await json(api, "resources", "POST", { name })).id;
  const root = "resources/" + rid;
  const file = root + "/files/station.csv";
  const bytes = "date,flow\n2025-04-02,1.25\n";
  const upload = await api.put(base + "/api/" + file, {
    data: Buffer.from(bytes),
    headers: { "Content-Type": "application/octet-stream" },
  });
  assert.equal(upload.status(), 202);
  const search = async () =>
    (await json(legacy, "discover/search?term=" + name)).some(
      (row) => row._id === rid,
    );
  assert.equal(await search(), false);
  const access = root + "/access/";
  await json(api, access, "PUT", { user_id: id, privilege: 2 });
  await json(api, access, "PUT", { group_id: group.id, privilege: 3 });
  await waitFor(search);
  assert.equal((await json(legacy, root + "/permission")).permission, "edit");
  const keys = await json(legacy, root + "/credentials", "POST");
  function checkBytes(allowed) {
    const run = spawnSync(
      "uv",
      ["run", "--offline", "--with", "boto3", "tests/integration/oidc_s3.py"],
      { input: JSON.stringify({ keys, rid, allowed, bytes }) },
    );
    assert.equal(run.status, 0);
  }
  checkBytes(true);
  await json(api, access + "?user_id=" + id, "DELETE");
  assert.equal((await json(legacy, root + "/permission")).permission, "view");
  checkBytes(true);
  await json(api, access + "?group_id=" + group.id, "DELETE");
  assert.equal(await search(), false);
  checkBytes(false);
  await json(api, access, "PUT", { group_id: group.id, privilege: 3 });
  await json(api, access, "PUT", { user_id: id, privilege: 2 });
  await other.close();
  console.log(
    "PASS direct edit, group view, Discover and existing S3 credential revocation",
    rid,
  );
  return { id, rid };
}
try {
  await signin("riverpilot", env.LEGACY_PASSWORD);
  assert.equal((await session()).username, "RiverPilot");
  await logout();
  console.log("PASS legacy login logout");
  await signup("RESERVEDPILOT", email, pw);
  assert.match(await page.locator("body").innerText(), /already|taken|exists/i);
  assert.equal((await session()).signedIn, false);
  await signup("alternate" + name, "reserved@river.example", pw);
  assert.match(await page.locator("body").innerText(), /already|taken|exists/i);
  assert.equal((await session()).signedIn, false);
  console.log(
    "PASS case-insensitive registration collision and reserved email",
  );
  await signup(name, email, pw);
  if (process.env.REQUIRE_VERIFIED_EMAIL === "true") {
    assert.equal((await session()).signedIn, false);
    await verifyEmail();
  }
  assert.equal((await session()).username, name);
  await logout();
  await signin(name, pw);
  assert.equal((await session()).username, name);
  console.log(
    "PASS signup and repeat login",
    process.env.REQUIRE_VERIFIED_EMAIL === "true"
      ? "verified"
      : "without verification",
  );
  const { id, rid } = await grants();
  await logout();
  const newEmail = await changeEmail();
  await signin(newEmail, env.LEGACY_PASSWORD);
  assert.equal((await session()).id, id);
  assert.equal(
    (await json(api, "resources/" + rid + "/permission")).permission,
    "edit",
  );
  await page.goto(base + "/resource-v2/" + rid);
  await page.getByText(name, { exact: true }).first().waitFor();
  console.log("PASS email change preserved legacy identity and permissions");
} catch (e) {
  console.log(
    "Failed",
    e.name,
    e.stack
      .split("\n")
      .filter((x) => x.includes("oidc.mjs"))
      .slice(-2),
    (await page.locator("body").innerText()).slice(0, 160),
  );
  process.exitCode = 1;
} finally {
  await browser.close();
}
