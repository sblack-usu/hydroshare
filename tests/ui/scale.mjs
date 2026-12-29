import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const [rid, count] = process.argv.slice(2);
const generic = process.env.PROFILE === "generic";
assert.equal(
  process.env.COMPOSE_PROJECT_NAME,
  generic ? "hs-csv-lab-82" : "hs-tiff-lab-71",
);
const origin = "http://127.0.0.1:19430";
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
  args: ["--js-flags=--max-old-space-size=2560"],
});
const p = await browser.newPage({
  httpCredentials: { username: "asdf", password: "asdf", origin },
  viewport: { width: 1350, height: 950 },
});
p.setDefaultTimeout(30000);
const errors = [];
p.on("pageerror", (e) => errors.push(e.message));
const cdp = await p.context().newCDPSession(p);
try {
  await p.goto(origin + "/api/session?require=true");
  for (const cycle of ["fresh", "reload"]) {
    const start = performance.now();
    const response = p.waitForResponse(
      (r) => r.url().endsWith("/summary") && r.status() === 200,
    );
    const nav =
      cycle === "fresh" ? p.goto(origin + "/resource-v2/" + rid) : p.reload();
    await (await response).finished();
    const metadata = performance.now() - start;
    await nav;
    const tree = p.locator("#fileExplorer .v-treeview");
    const paged = Number(count) > 100;
    const folder = paged ? p.getByRole("button", { name: "basin_00", exact: true }) : tree
      .locator(".v-list-item")
      .filter({ hasText: "basin_00" })
      .first();
    await folder.waitFor();
    if (!paged) await p
      .locator(".file-detail summary")
      .first()
      .waitFor({ state: "attached" });
    const ready = performance.now() - start;
    if (paged) await folder.click();
    else await folder.locator(".v-list-item__prepend button").first().click();
    await tree
      .getByText(generic ? "station_00000.csv" : "station_00000.tif", {
        exact: true,
      })
      .first()
      .waitFor();
    const open = performance.now() - start - ready;
    const heap = await cdp.send("Runtime.getHeapUsage");
    console.log(
      JSON.stringify({
        count,
        cycle,
        metadata,
        ready,
        open,
        heap: heap.usedSize,
        nodes: await p.locator("*").count(),
        errors,
      }),
    );
  }
} finally {
  await browser.close();
}
