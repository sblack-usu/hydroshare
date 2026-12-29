import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const password = readFileSync(".env", "utf8").match(/^ALICE=(.+)$/m)[1];
const browser = await chromium.launch({
  executablePath: process.env.HEADLESS_CHROME,
});
try {
  const page = await browser.newPage({
    httpCredentials: { username: "alice", password },
  });
  page.setDefaultTimeout(8000);
  page.on("pageerror", (e) => console.error(e.message));
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const title = "Browser" + Date.now();
  await page.goto(`http://127.0.0.1:${process.env.REPO_PORT || 19190}/`);
  assert.equal(
    (
      await (
        await page.request.get(new URL("/api/config", page.url()).href)
      ).json()
    ).doiMode,
    "mock",
  );
  await click("Sign in");
  await page.getByLabel("New dataset title").fill(title);
  await click("Create");
  await page.getByLabel("Description").fill("Browser test");
  await page.getByLabel("Creator").fill("Browser Author");
  await click("Save Changes");
  await page.getByText(/Saved\./).waitFor();
  await page.locator("input[type=file]").setInputFiles("test.tif");
  await page.getByText(/Uploaded\./).waitFor();
  await page.waitForTimeout(1000);
  await click("Refresh");
  await page.getByText("test.tif", { exact: true }).waitFor();
  await click("File URL");
  await page.getByText("Get file URL").waitFor();
  await click("Close");
  await click("Apply");
  await page.getByText("Access updated.").waitFor();
  await page.getByRole("combobox", { name: "Share with" }).press("Enter");
  await page.getByRole("option", { name: "group", exact: true }).click();
  await page.getByLabel("Group name or ID").fill("researchers");
  await click("Apply");
  await page.getByText(/Group [0-9]+ · View/).waitFor();
  page.on("dialog", (dialog) => dialog.accept());
  await click("Publish with mock DOI");
  await page
    .getByText(/Published · mock:/)
    .first()
    .waitFor();
  await click("← Discover");
  await page.getByLabel("Search datasets").fill(title);
  await click("Search");
  await page.getByText(title, { exact: true }).waitFor();
  assert(await page.getByText(title, { exact: true }).isVisible());
  console.log(
    "PASS browser create, edit, file upload, link dialog, sharing, publish and Discover",
  );
} finally {
  await browser.close();
}
