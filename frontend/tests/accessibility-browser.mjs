import assert from "node:assert/strict";
import { chromium } from "playwright";

const browser = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"]
});

try {
  const page = await browser.newPage({
    viewport: { width: 360, height: 800 },
    reducedMotion: "reduce"
  });
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.message));

  await page.goto("http://127.0.0.1:4173/?mock=1", {
    waitUntil: "domcontentloaded",
    timeout: 60000
  });
  await page.waitForSelector("#sidebar", { state: "attached", timeout: 30000 });
  await page.waitForSelector("#main-content h1", { timeout: 30000 });

  const sidebar = page.locator("#sidebar");
  const menu = page.locator("#menu-button");

  assert.equal(await menu.getAttribute("aria-controls"), "sidebar");
  assert.equal(await menu.getAttribute("aria-expanded"), "false");
  assert.equal(await sidebar.getAttribute("aria-hidden"), "true");
  assert.equal(await sidebar.evaluate(element => element.inert), true);

  await menu.click();
  await page.waitForFunction(
    () => document.querySelector("#sidebar")?.getAttribute("aria-hidden") === "false"
  );
  const drawerDiagnostic = await page.evaluate(() => {
    const sidebar = document.querySelector("#sidebar");
    const first = sidebar?.querySelector("button[data-tab]");
    return {
      viewport: window.innerWidth,
      mobile: window.matchMedia("(max-width: 760px)").matches,
      className: sidebar?.className,
      inert: sidebar?.inert,
      ariaHidden: sidebar?.getAttribute("aria-hidden"),
      firstExists: Boolean(first),
      firstTabIndex: first?.tabIndex,
      firstVisibility: first ? getComputedStyle(first).visibility : null,
      firstDisplay: first ? getComputedStyle(first).display : null,
      firstRect: first ? first.getBoundingClientRect().toJSON() : null,
      activeElement: document.activeElement?.outerHTML
    };
  });
  console.log("WFA drawer focus diagnostic:", JSON.stringify(drawerDiagnostic));
  await page.waitForFunction(() => document.querySelector("#sidebar")?.contains(document.activeElement));
  assert.equal(await menu.getAttribute("aria-expanded"), "true");
  assert.equal(
    await sidebar.evaluate(element => element.contains(document.activeElement)),
    true,
    "opening the mobile drawer should move focus into navigation"
  );

  await page.keyboard.press("Escape");
  await page.waitForFunction(
    () => document.querySelector("#sidebar")?.getAttribute("aria-hidden") === "true"
  );
  assert.equal(await sidebar.evaluate(element => element.inert), true);
  assert.equal(
    await page.evaluate(() => document.activeElement?.id),
    "menu-button",
    "Escape should restore focus to the menu button"
  );

  await page.keyboard.press("Tab");
  assert.equal(
    await sidebar.evaluate(element => element.contains(document.activeElement)),
    false,
    "closed mobile navigation must not receive keyboard focus"
  );

  await menu.click();
  await sidebar.locator('[data-tab="attrition"]').click();
  await page.waitForFunction(
    () => document.querySelector("#main-content h1")?.textContent.includes("Attrition risk review")
  );
  await page.waitForFunction(() => document.activeElement?.matches("#main-content h1"));
  assert.equal(
    await page.evaluate(() => document.activeElement?.textContent?.trim()),
    "Attrition risk review",
    "navigation should move focus to the new page heading"
  );
  await page.waitForSelector("#attrition-table .attrition-scroll", { timeout: 30000 });
  assert.equal(
    await page.locator("#attrition-table .attrition-scroll").getAttribute("role"),
    "region"
  );
  assert.ok(
    await page.locator("#attrition-table .attrition-scroll").getAttribute("aria-label")
  );

  for (const width of [360, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    assert.equal(overflow, false, `page-level horizontal overflow at ${width}px`);
  }

  assert.deepEqual(pageErrors, [], "dashboard should not emit uncaught browser errors");
  console.log("WFA-033 browser accessibility checks passed (360/390/768/1440px).");
} finally {
  await browser.close();
}
