import { test, expect } from "@playwright/test";
import { createDoctorAccount, login, loginAsAdmin, logout, registerPatient } from "./helpers";

test("a patient can register, see their booking, and see status update after being called in", async ({
  page,
}) => {
  const suffix = Date.now();
  const patientEmail = `patient-e2e-${suffix}@example.com`;
  const patientPassword = "patient-password123";
  const reason = `E2E visit ${suffix}`;

  // Register and land on an empty dashboard.
  await registerPatient(page, patientEmail, patientPassword);
  await expect(page.getByText("No bookings yet.")).toBeVisible();
  await logout(page);

  // Admin books a patient using the SAME email as the registered account.
  await loginAsAdmin(page);
  await page.getByLabel("Full name").fill("Pat Example");
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Email").fill(patientEmail);
  await page.getByLabel("Reason for visit").fill(reason);
  await page.getByRole("button", { name: /book patient/i }).click();
  await expect(page.getByText(/queue position/i)).toBeVisible();

  // Create a throwaway doctor to call the patient in.
  const doctorEmail = `doctor-patient-e2e-${suffix}@example.com`;
  const doctorPassword = "doctor-password123";
  await createDoctorAccount(page, doctorEmail, doctorPassword);
  await logout(page);

  // Patient sees the booking with a queue position (waiting).
  await login(page, patientEmail, patientPassword);
  await expect(page).toHaveURL(/\/patient$/);
  const row = page.getByRole("row", { name: new RegExp(reason) });
  await expect(row).toBeVisible();
  await expect(row).toContainText("waiting");
  await logout(page);

  // Doctor calls patients in until ours is reached (other e2e specs may have
  // left unrelated patients waiting ahead of ours in the global queue).
  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);
  // Other e2e specs may leave unrelated patients waiting ahead of ours in the
  // global queue, so call-next repeatedly until we reach our own booking.
  let called: { reason_for_visit?: string } | null = null;
  for (let attempt = 0; attempt < 20 && called?.reason_for_visit !== reason; attempt++) {
    const response = await page.request.post("http://localhost:8000/api/queue/call-next");
    if (!response.ok()) break;
    called = await response.json();
  }
  expect(called?.reason_for_visit).toBe(reason);
  await logout(page);

  // Patient's dashboard now shows in_consultation with no queue position.
  await login(page, patientEmail, patientPassword);
  await expect(page).toHaveURL(/\/patient$/);
  const updatedRow = page.getByRole("row", { name: new RegExp(reason) });
  await expect(updatedRow).toContainText("in_consultation");
  await expect(updatedRow).toContainText("–");
});
