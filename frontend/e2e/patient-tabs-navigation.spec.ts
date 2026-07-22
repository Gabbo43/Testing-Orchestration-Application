import { test, expect } from "@playwright/test";
import {
  createDoctorAccount,
  loginAsAdmin,
  logout,
  pickDoctorDateAndTime,
  registerPatient,
  tomorrowIso,
} from "./helpers";

test("a patient can register, see their profile, self-book, and see it on the dashboard", async ({
  page,
}) => {
  const suffix = Date.now();
  const patientEmail = `patient-tabs-e2e-${suffix}@example.com`;
  const patientPassword = "patient-password123";
  const doctorEmail = `doctor-tabs-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Tabs E2E ${suffix}`;
  const reason = `Self-booked visit ${suffix}`;

  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, "doctor-password123", doctorLabel);
  await logout(page);

  await registerPatient(page, patientEmail, patientPassword, "Tabs E2E Patient", "1992-03-15");
  await expect(page).toHaveURL(/\/patient$/);

  // Dashboard is active by default, no full navigation between tab clicks.
  await expect(page.getByRole("tab", { name: "Dashboard" })).toHaveAttribute(
    "aria-selected",
    "true"
  );
  await expect(page.getByText("No bookings yet.")).toBeVisible();

  // Registration tab shows exactly what was entered at signup.
  await page.getByRole("tab", { name: "Registration" }).click();
  await expect(page).toHaveURL(/\/patient$/);
  await expect(page.getByText("Tabs E2E Patient")).toBeVisible();
  await expect(page.getByText("1992-03-15")).toBeVisible();
  await expect(page.getByText(patientEmail)).toBeVisible();

  // Booking tab lets the patient self-create a booking.
  await page.getByRole("tab", { name: "Booking" }).click();
  await expect(page).toHaveURL(/\/patient$/);
  await pickDoctorDateAndTime(page, doctorLabel, tomorrowIso());
  await page.getByLabel(/reason for visit/i).fill(reason);
  await page.getByRole("button", { name: /^book$/i }).click();
  await expect(page.getByText("Booked with", { exact: false })).toBeVisible();

  // It shows up back on the Dashboard tab.
  await page.getByRole("tab", { name: "Dashboard" }).click();
  const row = page.getByRole("row", { name: new RegExp(reason) });
  await expect(row).toBeVisible();
  await expect(row).toContainText("scheduled");
  await expect(row).toContainText(doctorLabel);
});
