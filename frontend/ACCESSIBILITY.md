# Frontend accessibility and responsive verification

WFA-033 adds a dependency-free source regression check and a manual browser test matrix.

## Automated source checks

From the repository root:

```bash
node frontend/tests/accessibility-check.mjs
```

The check verifies document language and viewport metadata, a skip target, keyboard-visible focus, reduced-motion support, scrollable data regions, labelled chart alternatives, a keyboard-operable organisation tree, and an inert mobile navigation drawer while it is closed. This is a structural regression check, not a substitute for assistive-technology testing.

## Automated browser smoke test

With the mock server running and Google Chrome installed, install the pinned Playwright runner and execute the browser checks:

```bash
npm install --no-save --package-lock=false playwright@1.65.2
node frontend/tests/accessibility-browser.mjs
```

The test traverses every visible interactive control by Tab on Overview, Attrition and Organisation views, asserts visible focus indicators, tests mobile drawer state, Escape handling, focus restoration, keyboard exclusion of the closed drawer, navigation focus, labelled attrition and organisation-chart scroll regions, and page-level overflow at 360, 390, 768 and 1440 pixels.

## Manual verification matrix

Run the static mock dashboard:

```bash
cd frontend
python3 -m http.server 4173
```

Open `http://localhost:4173/?mock=1` and verify at 360 × 800, 390 × 844, 768 × 1024 and 1440 × 900:

- No page-level horizontal overflow; wide data tables and the organisation chart scroll within their own labelled regions.
- Tab and Shift+Tab reach every visible control; focus remains clearly visible.
- On mobile, the closed sidebar is removed from keyboard and accessibility navigation; open it, use Escape to close it, and confirm focus returns to the menu control.
- Use Enter and Space on organisation nodes; use the search field and all chart filters with a keyboard.
- Chart summaries and data tables communicate the same values without relying on colour.
- With reduced motion enabled, transitions and chart animations are suppressed.
- Check text and control contrast at 100% zoom; keep body text at 16px or larger.

## Lighthouse

Run Lighthouse against the local mock page after serving it:

```bash
npx --yes lighthouse@12.8.2 http://localhost:4173/?mock=1 \
  --only-categories=accessibility --output=json \
  --output-path=./lighthouse-accessibility.json \
  --chrome-flags="--headless --no-sandbox"
```

Record the numeric Accessibility category score, Lighthouse version, viewport, URL and date in the WFA-033 pull request. A local mock-mode score does not validate Cognito sign-in, API authorisation, or the eventual hosted CloudFront response; those remain separate release checks.
