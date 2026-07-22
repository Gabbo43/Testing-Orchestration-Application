import { test, expect, type Page } from "@playwright/test";
import { createDoctorAccount, loginAsAdmin, pickDoctorDateAndTime, tomorrowIso } from "./helpers";

async function bookingOutcome(page: Page): Promise<"confirmed" | "rejected"> {
  const confirmation = page.getByText("Booked with", { exact: false });
  const alert = page.getByRole("alert");
  await Promise.race([
    confirmation.waitFor({ state: "visible" }),
    alert.waitFor({ state: "visible" }),
  ]);
  return (await confirmation.isVisible()) ? "confirmed" : "rejected";
}

test("booking a patient with a doctor, date, and time shows a confirmation", async ({ page }) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-booking-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Booking E2E ${suffix}`;
  const patientName = `Alice E2E ${suffix}`;

  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, "doctor-password123", doctorLabel);
  await page.reload();

  await page.getByLabel("Full name").fill(patientName);
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Phone").fill("+1-555-0100");
  await pickDoctorDateAndTime(page, doctorLabel, tomorrowIso());
  await page.getByLabel("Reason for visit").fill("Persistent cough");
  await page.getByRole("button", { name: /book patient/i }).click();

  const confirmation = page.getByText("Booked with", { exact: false });
  await expect(confirmation).toBeVisible();
  await expect(confirmation).toContainText(doctorLabel);
});

test("two admins racing to book the exact same doctor and slot: only one succeeds", async ({
  browser,
}) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-conflict-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Conflict E2E ${suffix}`;
  const dateStr = tomorrowIso();

  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const pageA = await contextA.newPage();
  const pageB = await contextB.newPage();

  await loginAsAdmin(pageA);
  await createDoctorAccount(pageA, doctorEmail, "doctor-password123", doctorLabel);
  await loginAsAdmin(pageB);
  await pageA.reload();
  await pageB.reload();

  await pageA.getByLabel("Full name").fill(`First E2E ${suffix}`);
  await pageA.getByLabel("Date of birth").fill("1990-04-12");
  await pageA.getByLabel("Phone").fill("+1-555-0100");
  await pickDoctorDateAndTime(pageA, doctorLabel, dateStr);
  const contestedSlotValue = await pageA.getByLabel("Time").inputValue();
  await pageA.getByLabel("Reason for visit").fill("First visit");

  // Both admins target the exact same doctor+slot, simulating two people
  // racing for the last open appointment before either has resubmitted.
  await pageB.getByLabel("Full name").fill(`Second E2E ${suffix}`);
  await pageB.getByLabel("Date of birth").fill("1985-01-01");
  await pageB.getByLabel("Phone").fill("+1-555-0200");
  await pageB.getByLabel("Doctor").selectOption({ label: doctorLabel });
  await pageB.getByLabel("Date", { exact: true }).fill(dateStr);
  await expect(pageB.getByLabel("Time").locator("option")).not.toHaveCount(1);
  await pageB.getByLabel("Time").selectOption({ value: contestedSlotValue });
  await pageB.getByLabel("Reason for visit").fill("Second visit");

  await Promise.all([
    pageA.getByRole("button", { name: /book patient/i }).click(),
    pageB.getByRole("button", { name: /book patient/i }).click(),
  ]);

  const [outcomeA, outcomeB] = await Promise.all([bookingOutcome(pageA), bookingOutcome(pageB)]);
  expect([outcomeA, outcomeB].sort()).toEqual(["confirmed", "rejected"]);

  await contextA.close();
  await contextB.close();
});
