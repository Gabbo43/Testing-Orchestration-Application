import { test, expect } from "@playwright/test";
import { loginAsAdmin } from "./helpers";

// KAN-37: primary elements render in the red palette; layout is unchanged.

const RED = "rgb(220, 38, 38)";
const RED_HOVER = "rgb(185, 28, 28)";
const RED_LIGHT = "rgb(254, 242, 242)";

test("login button uses the red primary, darkens on hover, keeps its size", async ({ page }) => {
  await page.goto("/login");
  const button = page.locator('button[type="submit"]');

  await expect(button).toHaveCSS("background-color", RED);
  await expect(button).toHaveCSS("color", "rgb(255, 255, 255)");
  await expect(button).toHaveCSS("padding", "8px 16px");
  await expect(button).toHaveCSS("border-radius", "6px");

  await button.hover();
  await expect(button).toHaveCSS("background-color", RED_HOVER);
});

test("active tab and section headings use the red palette", async ({ page }) => {
  await loginAsAdmin(page); // lands on the admin dashboard at "/"

  const activeTab = page.locator('[role="tab"][aria-selected="true"]');
  await expect(activeTab).toHaveCSS("background-color", RED_LIGHT);
  await expect(activeTab).toHaveCSS("color", RED_HOVER);

  await expect(page.locator("main h2").first()).toHaveCSS("color", RED);
});
