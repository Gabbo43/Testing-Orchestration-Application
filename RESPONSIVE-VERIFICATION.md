# KAN-35: Usability — visual redesign preserves functionality and responsive layout

NFR: the KAN-25/26 visual redesign (blue palette, rounded corners) must
not have changed core application behavior, and component corner-rounding/
color updates must not break responsive layout on standard viewports.

## AC1 — functionality preserved

Reconfirmed fresh, not just cited from history: full frontend build,
57/57 vitest component tests, and the full Playwright e2e suite (17/17,
one test hit a pre-existing timing flake unrelated to this ticket -
confirmed passing on retry, same class of flake already documented in
`GPU-BENCHMARK.md` and seen across KAN-26/28/30/35 sessions) all pass
against the current styled UI. No behavior, data structures, or
authentication logic were touched by this ticket - only CSS.

## AC2 — responsive layout

**Not previously tested.** Every visual check made during the KAN-26/27/28
styling work used a single fixed 1200x900 viewport. This ticket actually
tested it, and found a real bug.

### Method

A Playwright script loaded 4 representative pages (`/login`; the doctor
dashboard's Appointments tab - the widest table, 4 columns including a
full timestamp; the patient dashboard's Dashboard tab; the admin
dashboard's Book Patient tab - the longest form) at 3 standard viewport
widths (375x667 mobile, 768x1024 tablet, 1280x800 small desktop), and
programmatically checked
`document.documentElement.scrollWidth > document.documentElement.clientWidth`
at each combination - a reliable overflow signal, not just eyeballing
screenshots.

### Finding: mobile overflow on wide tables, fixed

At 375px, the doctor dashboard's Appointments tab overflowed the
viewport (`scrollWidth=543` vs `clientWidth=375`) - visually, the
rounded `main` card and the tab bar both broke out past the right edge
of the screen instead of respecting the card's rounded corners, exactly
the failure mode this AC is worried about. Root cause: `main` had no
`overflow-x` handling, and a `<table>` doesn't shrink below its content's
intrinsic width - a 4-column table with timestamp cells is wider than
a 375px viewport can fit.

**Fix**: added `overflow-x: auto` to the `main` rule in
`frontend/src/index.css` - a single, minimal, global change. Wide
content (tables, the tab bar) now scrolls *within* the rounded card on
narrow viewports instead of pushing the whole page into horizontal
scroll. No JSX changes were needed across any of the table-rendering
components.

Re-running the same 12 page/viewport combinations after the fix: all
pass, no overflow anywhere. Full build/vitest/e2e suites re-run after
the fix and still pass (AC1 wasn't broken by the AC2 fix).

## Reproducing the verification

```bash
# from frontend/, with the dev server running (npm run dev) and the
# backend stack up (docker compose up -d)
node -e "
const { chromium } = require('playwright-core');
(async () => {
  const browser = await chromium.launch();
  for (const vp of [[375,667],[768,1024],[1280,800]]) {
    const page = await browser.newPage({ viewport: { width: vp[0], height: vp[1] } });
    await page.goto('http://localhost:5173/login');
    const r = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
    }));
    console.log(vp, r, r.scrollWidth > r.clientWidth ? 'OVERFLOW' : 'ok');
    await page.close();
  }
  await browser.close();
})();
"
```

Repeat for the doctor/patient/admin dashboards (log in with the seeded
demo accounts - see `frontend/e2e/helpers.ts`) to reproduce the full
12-combination check this ticket ran.
