import { chromium } from "playwright-core";
import assert from "node:assert/strict";

// Supply the private resource ID and unique title token from discover_test.py.
const [id, token] = process.argv.slice(2);
assert.match(id, /^[0-9a-f]{32}$/);
assert.ok(token);
const browser = await chromium.launch({ executablePath: process.env.HEADLESS_CHROME });
async function verify(host, direct) {
  const origin = "http://" + host + ":" + (process.env.REPO_PORT || 19190);
  const url = origin + "/resource-v2/" + id;
  let page = await browser.newPage({
    httpCredentials: { username: "asdf", password: "asdf", origin }
  });
  page.setDefaultTimeout(12000);
  let reads = 0;
  page.context().on("request", r => { if (r.url().endsWith("/metadata")) reads++; });
  const button = name => page.getByRole("button", {name, exact: true});
  await page.goto(direct ? url : origin + "/");
  if (direct) {
    await button("Sign in to view").waitFor();
    assert.equal(reads, 0);
    assert.equal(await page.getByText(token, {exact:false}).count(), 0);
    await button("Sign in to view").click();
  } else {
    await page.getByLabel("Subject keywords").first().waitFor();
    await button("Sign in").click();
    await button("Create resource").waitFor();
    const link = page.getByRole("link", {name: new RegExp(token)}).first();
    const opened = page.waitForEvent("popup");
    await link.click();
    page = await opened;
    page.setDefaultTimeout(12000);
  }
  await page.waitForURL(url);
  await page.locator("h1").filter({hasText:token}).first().waitFor();
  await button("Edit metadata").waitFor();
  await page.locator(".file-detail summary").filter({hasText:"elevation.tif"}).first().click();
  const config = await page.evaluate(async () => (await fetch("/api/config")).json());
  if (config.profile === "scientific") await page.getByText("Raster bands").first().waitFor();
  assert.ok(reads);
  console.log("PASS", origin, direct ? "private link sign-in" : "Discover sign-in and result", id);
  await page.context().close();
}
try {
  for (const host of ["127.0.0.1", "localhost"]) {
    await verify(host, true);
    await verify(host, false);
  }
} finally {
  await browser.close();
}
