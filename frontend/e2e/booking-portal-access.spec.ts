import { test, expect } from "@playwright/test";
import { loginAsAdmin } from "./helpers";

test("visiting the booking portal without a session redirects to login", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
});

test("logged-in admin can access the booking portal, and logging out redirects again", async ({
  page,
}) => {
  await loginAsAdmin(page);
  await expect(page.getByRole("heading", { name: /book a patient/i })).toBeVisible();

  await page.request.post("http://localhost:8000/api/auth/logout");

  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
});
