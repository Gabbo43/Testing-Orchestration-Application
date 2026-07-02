import { test, expect } from "@playwright/test";
import { createDoctorAccount, login, loginAsAdmin, logout } from "./helpers";

test("visiting the queue dashboard without a session redirects to login", async ({ page }) => {
  await page.goto("/queue");
  await expect(page).toHaveURL(/\/login$/);
});

test("a logged-in admin visiting the queue dashboard is redirected to their own dashboard", async ({
  page,
}) => {
  await loginAsAdmin(page);
  await page.goto("/queue");
  await expect(page).toHaveURL(/\/$/);
});

test("a logged-in doctor can access the queue dashboard", async ({ page }) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-access-e2e-${suffix}@example.com`;
  const doctorPassword = "doctor-password123";

  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, doctorPassword);
  await logout(page);

  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("heading", { name: /consultation queue/i })).toBeVisible();
});

test("calling the next patient with no valid doctor session is rejected by the API", async ({
  page,
}) => {
  const response = await page.request.post("http://localhost:8000/api/queue/call-next");
  expect(response.status()).toBe(401);
});
