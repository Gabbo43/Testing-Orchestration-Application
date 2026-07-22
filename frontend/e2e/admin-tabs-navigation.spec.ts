import { test, expect } from "@playwright/test";
import { loginAsAdmin } from "./helpers";

test("an admin can switch between the Book Patient and Accounts tabs without a full page reload", async ({
  page,
}) => {
  const suffix = Date.now();
  const newDoctorEmail = `admin-tabs-e2e-${suffix}@example.com`;

  await loginAsAdmin(page);
  await expect(page).toHaveURL(/\/$/);

  // Book Patient is active by default.
  await expect(page.getByRole("tab", { name: "Book Patient" })).toHaveAttribute(
    "aria-selected",
    "true"
  );
  await expect(page.getByRole("heading", { name: "Book a Patient" })).toBeVisible();

  await page.getByRole("tab", { name: "Accounts" }).click();
  await expect(page).toHaveURL(/\/$/); // still the same route - no full navigation
  await expect(page.getByRole("tab", { name: "Accounts" })).toHaveAttribute(
    "aria-selected",
    "true"
  );
  await expect(page.getByRole("heading", { name: "Book a Patient" })).not.toBeVisible();

  // The Accounts tab is a real, working interface.
  await page.getByLabel("Email").fill(newDoctorEmail);
  await page.getByLabel("Password").fill("doctor-password123");
  await page.getByLabel("Role").selectOption("doctor");
  await page.getByRole("button", { name: /create account/i }).click();
  await expect(page.getByText(new RegExp(newDoctorEmail))).toBeVisible();

  await page.getByRole("tab", { name: "Book Patient" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: "Book a Patient" })).toBeVisible();
});
