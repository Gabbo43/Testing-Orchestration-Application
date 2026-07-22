import { test, expect } from "@playwright/test";
import {
  BOOTSTRAP_ADMIN_EMAIL,
  BOOTSTRAP_ADMIN_PASSWORD,
  SEED_DOCTOR_EMAIL,
  SEED_DOCTOR_PASSWORD,
  SEED_PATIENT_EMAIL,
  SEED_PATIENT_PASSWORD,
} from "./helpers";

test("logging in with the wrong password shows a generic error and stays on /login", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(BOOTSTRAP_ADMIN_EMAIL);
  await page.getByLabel("Password").fill("not-the-right-password");
  await page.getByRole("button", { name: /log in/i }).click();

  await expect(page.getByRole("alert")).toHaveText("Invalid email or password.");
  await expect(page).toHaveURL(/\/login$/);
});

test("logging in with the seeded bootstrap admin redirects to the booking portal", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(BOOTSTRAP_ADMIN_EMAIL);
  await page.getByLabel("Password").fill(BOOTSTRAP_ADMIN_PASSWORD);
  await page.getByRole("button", { name: /log in/i }).click();

  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: /book a patient/i })).toBeVisible();
});

test("logging in with the seeded demo doctor redirects to the doctor dashboard", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(SEED_DOCTOR_EMAIL);
  await page.getByLabel("Password").fill(SEED_DOCTOR_PASSWORD);
  await page.getByRole("button", { name: /log in/i }).click();

  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("heading", { name: /doctor dashboard/i })).toBeVisible();
});

test("logging in with the seeded demo patient redirects to the patient dashboard", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(SEED_PATIENT_EMAIL);
  await page.getByLabel("Password").fill(SEED_PATIENT_PASSWORD);
  await page.getByRole("button", { name: /log in/i }).click();

  await expect(page).toHaveURL(/\/patient$/);
  await expect(page.getByRole("heading", { name: /patient dashboard/i })).toBeVisible();
});
