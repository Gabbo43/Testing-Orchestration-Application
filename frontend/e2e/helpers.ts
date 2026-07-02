import { expect, type Page } from "@playwright/test";

export const BOOTSTRAP_ADMIN_EMAIL = "admin@opdvertex.com";
export const BOOTSTRAP_ADMIN_PASSWORD = "dev-admin-password";

export async function loginAsAdmin(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(BOOTSTRAP_ADMIN_EMAIL);
  await page.getByLabel("Password").fill(BOOTSTRAP_ADMIN_PASSWORD);
  await page.getByRole("button", { name: /log in/i }).click();
  await expect(page).toHaveURL(/\/$/);
}
