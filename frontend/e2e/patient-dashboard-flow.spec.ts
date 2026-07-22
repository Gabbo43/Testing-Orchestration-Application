import { test, expect } from "@playwright/test";
import {
  createDoctorAccount,
  login,
  loginAsAdmin,
  logout,
  pickDoctorDateAndTime,
  registerPatient,
  tomorrowIso,
} from "./helpers";

test("a patient can register, see their booking, and see status update after the doctor starts it", async ({
  page,
}) => {
  const suffix = Date.now();
  const patientEmail = `patient-e2e-${suffix}@example.com`;
  const patientPassword = "patient-password123";
  const doctorEmail = `doctor-patient-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Patient E2E ${suffix}`;
  const doctorPassword = "doctor-password123";
  const reason = `E2E visit ${suffix}`;

  // Register and land on an empty dashboard.
  await registerPatient(page, patientEmail, patientPassword);
  await expect(page.getByText("No bookings yet.")).toBeVisible();
  await logout(page);

  // Admin creates a throwaway doctor, then books the SAME patient email
  // with that doctor for a specific date and time.
  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, doctorPassword, doctorLabel);
  await page.reload();

  await page.getByLabel("Full name").fill("Pat Example");
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Email").fill(patientEmail);
  await pickDoctorDateAndTime(page, doctorLabel, tomorrowIso());
  await page.getByLabel("Reason for visit").fill(reason);
  await page.getByRole("button", { name: /book patient/i }).click();
  await expect(page.getByText("Booked with", { exact: false })).toBeVisible();
  await logout(page);

  // Patient sees the scheduled booking with the doctor's name.
  await login(page, patientEmail, patientPassword);
  await expect(page).toHaveURL(/\/patient$/);
  const row = page.getByRole("row", { name: new RegExp(reason) });
  await expect(row).toBeVisible();
  await expect(row).toContainText("scheduled");
  await expect(row).toContainText(doctorLabel);
  const bookingId = (await row.getAttribute("data-booking-id")) ?? undefined;
  await logout(page);

  // Doctor starts this specific appointment.
  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);
  expect(bookingId).toBeTruthy();
  const startResponse = await page.request.post(
    `http://localhost:8000/api/appointments/${bookingId}/start`
  );
  expect(startResponse.ok()).toBe(true);
  await logout(page);

  // Patient's dashboard now shows in_consultation.
  await login(page, patientEmail, patientPassword);
  await expect(page).toHaveURL(/\/patient$/);
  const updatedRow = page.getByRole("row", { name: new RegExp(reason) });
  await expect(updatedRow).toContainText("in_consultation");
});
