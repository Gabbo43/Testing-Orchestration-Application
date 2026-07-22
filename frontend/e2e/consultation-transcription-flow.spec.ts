import { test, expect } from "@playwright/test";
import {
  createDoctorAccount,
  login,
  loginAsAdmin,
  logout,
  pickDoctorDateAndTime,
  tomorrowIso,
} from "./helpers";

test("doctor can open a consultation, record, and see a transcript state after stopping", async ({
  page,
}) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-transcribe-e2e-${suffix}@example.com`;
  const doctorLabel = `Dr. Transcribe E2E ${suffix}`;
  const doctorPassword = "doctor-password123";
  const reason = `Transcription E2E ${suffix}`;
  const patientEmail = `pat-example-${suffix}@example.com`;

  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, doctorPassword, doctorLabel);
  await page.reload();

  await page.getByLabel("Full name").fill("Pat Example");
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Phone").fill("+1-555-0100");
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
  const startResponse = await page.request.post(
    `http://localhost:8000/api/appointments/${appointment.booking_id}/start`
  );
  expect(startResponse.ok()).toBe(true);

  await page.goto(`/consultation/${appointment.booking_id}`);
  await expect(page.getByText("Pat Example", { exact: false })).toBeVisible();
  await expect(page.getByText("No transcript yet.")).toBeVisible();

  await page.getByRole("button", { name: /start recording/i }).click();
  await expect(page.getByText("Recording...")).toBeVisible();

  await page.getByRole("button", { name: /stop recording/i }).click();

  // A real (fake-device) recording goes through the actual transcription
  // service here - content isn't asserted (the fake device emits a synthetic
  // pattern, not real speech), only that some transcript state now exists.
  await expect(page.getByText("No transcript yet.")).not.toBeVisible({ timeout: 30_000 });

  // Note generation is auto-triggered right after the transcript appears and
  // goes through the real (CPU-only) local LLM - slower than transcription,
  // and not content-asserted for the same reason (synthetic audio in, no
  // claim about clinical accuracy), only that generation completes. Wait
  // directly for the finished-note heading rather than for "No note yet."
  // to disappear - that text vanishes the instant generation *starts*
  // ("Generating note..." replaces it immediately), not when it finishes.
  await expect(page.getByRole("heading", { name: "Draft Prescription" })).toBeVisible({
    timeout: 90_000,
  });

  // Clinical Alerts are generated in the same LLM call as the note, so no
  // extra wait is needed here. Presence-only check: whether the model
  // flagged zero or several suggestions from this garbled synthetic-audio
  // transcript is exactly as unpredictable as the note content above.
  await expect(page.getByRole("heading", { name: "Clinical Alerts" })).toBeVisible();

  // Editing and approving the prescription are fully deterministic (no LLM
  // involved), unlike generation above, so this can assert real content.
  const medicationsField = page.getByLabel(/medications/i);
  await medicationsField.fill("Ibuprofen 400mg TID");
  await page.getByRole("button", { name: /^save$/i }).click();
  await expect(medicationsField).toHaveValue("Ibuprofen 400mg TID");

  await page.getByRole("button", { name: /^approve$/i }).click();
  await expect(page.getByText(/Approved/)).toBeVisible();
  await expect(medicationsField).not.toBeVisible();
  await expect(page.getByText("Ibuprofen 400mg TID")).toBeVisible();

  // Sending is also fully deterministic (real local SMTP to Mailpit, no LLM).
  await page.getByRole("button", { name: /send prescription/i }).click();
  await expect(page.getByText(new RegExp(`Sent to ${patientEmail}`))).toBeVisible();
});
