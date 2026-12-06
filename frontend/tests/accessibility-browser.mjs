import assert from "node:assert/strict";
import { chromium } from "playwright";

async function assertKeyboardReachability(page, label) {
  const targetIds = await page.evaluate(() => {
    const selector = [
      "a[href]",
      "button:not([disabled])",
      "input:not([disabled])",
      "select:not([disabled])",
      "textarea:not([disabled])",
      "summary",
      '[role="button"][tabindex="0"]'
    ].join(",");
    return [...document.querySelectorAll(selector)]
      .filter(element => {
        const style = getComputedStyle(element);
        return element.getClientRects().length > 0
          && style.display !== "none"
          && style.visibility === "visible"
          && !element.closest('[inert], [aria-hidden="true"]');
      })
      .map((element, index) => {
        element.setAttribute("data-a11y-tab-target", String(index));
        return String(index);
      });
  });
  assert.ok(targetIds.length > 0, `${label}: expected visible interactive controls`);

  await page.evaluate(() => document.activeElement?.blur());
  const reached = new Set();
  const focusIndicatorFailures = [];

  for (let index = 0; index < targetIds.length + 5; index += 1) {
    await page.keyboard.press("Tab");
    const result = await page.evaluate(() => {
      const active = document.activeElement;
      const id = active?.getAttribute("data-a11y-tab-target");
      if (id !== null && id !== undefined) {
        active.setAttribute("data-a11y-tab-reached", "true");
      }
      return {
        id,
        focusVisible: active?.matches(":focus-visible"),
        outline: getComputedStyle(active).outlineStyle
      };
    });
    if (result.id !== null && result.id !== undefined) {
      reached.add(result.id);
      if (!result.focusVisible || result.outline === "none") {
        focusIndicatorFailures.push(result.id);
      }
    }
    if (reached.size === targetIds.length) break;
  }

  const missing = targetIds.filter(id => !reached.has(id));
  await page.evaluate(() => {
    document.querySelectorAll("[data-a11y-tab-target]").forEach(element => {
      element.removeAttribute("data-a11y-tab-target");
      element.removeAttribute("data-a11y-tab-reached");
    });
  });
  assert.deepEqual(missing, [], `${label}: controls missing from sequential Tab order`);
  assert.deepEqual(
    focusIndicatorFailures,
    [],
    `${label}: keyboard-focused controls must have a visible focus indicator`
  );
}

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
  await assertKeyboardReachability(page, "overview");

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
  await page.waitForFunction(
    () => document.querySelector("#sidebar")?.contains(document.activeElement)
  );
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
  await assertKeyboardReachability(page, "attrition review");

  await page.locator('.mobile-nav [data-tab="org"]').click();
  await page.waitForSelector("#org-chart .org-canvas-wrap", { timeout: 30000 });
  assert.equal(
    await page.locator("#org-chart .org-canvas-wrap").getAttribute("role"),
    "region"
  );
  assert.ok(
    await page.locator("#org-chart .org-canvas-wrap").getAttribute("aria-label")
  );
  await assertKeyboardReachability(page, "organisation chart");

  for (const width of [360, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    assert.equal(overflow, false, `page-level horizontal overflow at ${width}px`);
  }

  assert.deepEqual(pageErrors, [], "dashboard should not emit uncaught browser errors");
  console.log(
    "WFA-033 browser accessibility checks passed: tab order, visible focus, drawer, tables and 360/390/768/1440px."
  );
} finally {
  await browser.close();
}
