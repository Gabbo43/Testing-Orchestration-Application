import { test, expect } from "@playwright/test";
import { SEED_DOCTOR_EMAIL, SEED_DOCTOR_PASSWORD, login } from "./helpers";

test("a doctor can switch between all 4 dashboard tabs without a full page reload", async ({
  page,
}) => {
  await login(page, SEED_DOCTOR_EMAIL, SEED_DOCTOR_PASSWORD);
  await expect(page).toHaveURL(/\/queue$/);

  // Home is active by default.
  await expect(page.getByRole("tab", { name: "Home" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("heading", { name: /currently in consultation/i })).toBeVisible();

  await page.getByRole("tab", { name: "Appointments" }).click();
  await expect(page).toHaveURL(/\/queue$/); // still the same route - no full navigation
  await expect(page.getByRole("tab", { name: "Appointments" })).toHaveAttribute(
    "aria-selected",
    "true"
  );
  await expect(page.getByRole("heading", { name: /currently in consultation/i })).not.toBeVisible();

  await page.getByRole("tab", { name: "Prescriptions" }).click();
  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("tab", { name: "Prescriptions" })).toHaveAttribute(
    "aria-selected",
    "true"
  );

  await page.getByRole("tab", { name: "Patients" }).click();
  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("tab", { name: "Patients" })).toHaveAttribute(
    "aria-selected",
    "true"
  );

  await page.getByRole("tab", { name: "Home" }).click();
  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("heading", { name: /currently in consultation/i })).toBeVisible();
});
