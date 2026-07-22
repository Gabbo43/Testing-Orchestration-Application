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

test("a patient can see a doctor's approved prescription on their Prescriptions tab", async ({
  page,
}) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-rx-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Rx E2E ${suffix}`;
  const doctorPassword = "doctor-password123";
  const patientEmail = `patient-rx-e2e-${suffix}@example.com`;
  const patientPassword = "patient-password123";
  const reason = `Prescription E2E ${suffix}`;

  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, doctorPassword, doctorLabel);
  await page.reload();

  await page.getByLabel("Full name").fill("Rx Flow Patient");
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Email").fill(patientEmail);
  await pickDoctorDateAndTime(page, doctorLabel, tomorrowIso());
  await page.getByLabel("Reason for visit").fill(reason);
  await page.getByRole("button", { name: /book patient/i }).click();
  await expect(page.getByText("Booked with", { exact: false })).toBeVisible();

  await logout(page);
  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);

  const appointments = await page.request
    .get(`http://localhost:8000/api/appointments?date=${tomorrowIso()}`)
    .then((r) => r.json());
  const appointment = appointments.entries.find(
    (entry: { reason_for_visit: string }) => entry.reason_for_visit === reason
  );
  expect(appointment).toBeTruthy();
  await page.request.post(`http://localhost:8000/api/appointments/${appointment.booking_id}/start`);

  await page.goto(`/consultation/${appointment.booking_id}`);
  await page.getByRole("button", { name: /start recording/i }).click();
  await page.getByRole("button", { name: /stop recording/i }).click();

  // A real (fake-device) recording goes through the actual transcription and
  // summarization pipeline, same as consultation-transcription-flow.spec.ts.
  await expect(page.getByRole("heading", { name: "Draft Prescription" })).toBeVisible({
    timeout: 90_000,
  });

  await page.getByRole("button", { name: /^approve$/i }).click();
  await expect(page.getByText(/Approved/)).toBeVisible();
  await logout(page);

  // Registering here (after the booking already exists with this email)
  // links the account and lands on the patient dashboard.
  await registerPatient(page, patientEmail, patientPassword, "Rx Flow Patient", "1990-04-12");
  await page.getByRole("tab", { name: "Prescriptions" }).click();

  const row = page.getByRole("row", { name: new RegExp(doctorLabel) });
  await expect(row).toBeVisible();
});
