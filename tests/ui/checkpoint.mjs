import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const origin = process.env.CHECKPOINT_ORIGIN;
assert.equal(origin, "https://127.0.0.1:19472");
try {
  const bad = await browser.newPage({
    ignoreHTTPSErrors: true,
    httpCredentials: { username: "asdf", password: "asdf", origin },
  });
  assert.equal(
    (await bad.request.get(origin + "/api/session?require=true")).status(),
    401,
  );
  const p = await browser.newPage({
    ignoreHTTPSErrors: true,
    httpCredentials: {
      send: "always",
      username: "reviewer",
      password: JSON.parse(readFileSync(process.env.ACCOUNT_PATH)).reviewer,
      origin,
    },
  });
  p.setDefaultTimeout(18000);
  p.on("response", (r) => {
    if (r.status() >= 400) console.log(r.status(), new URL(r.url()).pathname);
  });
  await p.goto(origin + "/");
  const btn = (name) => p.getByRole("button", { name, exact: true }).first();
  await btn("Sign in").click();
  await btn("Create resource").click();
  const title = "Synthetic cloud check " + Date.now();
  await p.getByLabel("Resource title").fill(title);
  await btn("Create").click();
  await p.waitForURL("**/resource-v2/**");
  await p.getByText(title, { exact: true }).first().waitFor();
  const id = p.url().split("/resource-v2/")[1].split("/")[0];
  const root = origin + "/api/resources/" + id;
  const res = await p.request.get(root + "/summary");
  assert.equal(res.status(), 200);
  const before = await res.json();
  assert.ok(
    before.subjectOf.every((x) => x["@id"].startsWith(root + "/inventory/")),
  );
  const response = await p.request.put(root + "/files/readme.txt", {
    data: "synthetic",
    headers: {
      "If-None-Match": "*",
      "Content-Type": "application/octet-stream",
    },
  });
  assert.equal(response.status(), 202);
  await p.waitForFunction(
    async (root) =>
      (await (await fetch(root + "/summary")).json())["hs:fileCount"] === 1,
    root,
  );
  assert.equal(
    await (await p.request.get(root + "/files/readme.txt")).text(),
    "synthetic",
  );
  await p.goto(origin + "/");
  await p
    .getByRole("link", { name: new RegExp(title) })
    .first()
    .waitFor();
  console.log(
    "PASS default credentials rejected, colleague login, browser creation, canonical links, file round trip, extraction and Atlas",
  );
} finally {
  await browser.close();
}
