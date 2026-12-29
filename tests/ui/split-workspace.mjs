import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
assert.ok(process.env.COMPOSE_PROJECT_NAME.startsWith("hs-compat-lab-"));
const [title] = process.argv.slice(2);
const origin = "http://127.0.0.1:"+process.env.REPO_PORT;
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
try {
  const page = await browser.newPage({
    httpCredentials: {
      origin,
      username: "bob",
      password: readFileSync(".env", "utf8").match(/^BOB=(.+)$/m)[1],
    },
  });
  const api = [];
  page.on("request", (r) => api.push(new URL(r.url()).pathname));
  await page.goto(origin + "/api/session?require=true");
  await page.goto(origin + "/my-resources/");
  await page
    .getByText(title, { exact: true })
    .first()
    .waitFor({ timeout: 8000 });
  assert(
    api.includes("/api/my-resources") &&
      !api.some((x) => x.startsWith("/api/discover/")),
  );
  console.log(
    "PASS fresh browser My Resources renders a shared resource without an Atlas row",
  );
} finally {
  await browser.close();
}
