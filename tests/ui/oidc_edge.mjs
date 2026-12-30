import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const isolated = process.env.HS_RUN_TEST === "1";
const base = isolated ? "https://127.0.0.1:19880" : "https://127.0.0.1:19768";
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
const p = await browser.newPage({ ignoreHTTPSErrors: true });
p.setDefaultTimeout(12000);
const users = isolated ? {} : JSON.parse(readFileSync(process.env.ACCOUNT_PATH));
try {
  for (const username of isolated ? ["signup"] : ["sblack", "demo_brook", "signup"]) {
    await p.goto(base, {waitUntil: "networkidle"});
    await p.getByRole("button", { name: /^sign in$/i }).click();
    await p.waitForURL(base + "/auth/realms/**");
    let name = username;
    if (username === "signup") {
      await p.getByRole("link", { name: "Register" }).click();
      name = "fresh" + Date.now();
      const password = crypto.randomUUID();
      for (const [id, val] of Object.entries({
        username: name,
        email: name + "@river.example",
        firstName: "River",
        lastName: "Test",
        password,
        "password-confirm": password,
      }))
        await p.locator("#" + id).fill(val);
      await p.locator("input[type=submit],button[type=submit]").first().click();
    } else {
      await p.locator("#username").fill(name);
      await p.locator("#password").fill(users[name]);
      await p.locator("#kc-login").click();
    }
    await p.waitForURL(base + "/");
    assert.equal(
      (await (await p.request.get(base + "/api/session")).json()).username,
      name,
    );
    console.log("PASS", username);
    await p.getByRole("button", { name: /^sign out$/i }).click();
    await p.getByRole("button", { name: /^sign in$/i }).waitFor();
  }
} catch (e) {
  console.log(
    e.name,
    new URL(p.url()).pathname,
    (await p.locator("body").innerText()).slice(0, 160),
  );
  process.exitCode = 1;
} finally {
  await browser.close();
}
