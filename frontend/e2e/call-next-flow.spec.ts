import { test, expect } from "@playwright/test";
import { createDoctorAccount, login, loginAsAdmin, logout } from "./helpers";

async function bookPatient(
  page: import("@playwright/test").Page,
  name: string,
  dob: string,
  reason: string
) {
  await page.goto("/");
  await page.getByLabel("Full name").fill(name);
  await page.getByLabel("Date of birth").fill(dob);
  await page.getByLabel("Phone").fill("+1-555-0100");
  await page.getByLabel("Reason for visit").fill(reason);
  await page.getByRole("button", { name: /book patient/i }).click();
  await expect(page.getByText(/queue position/i)).toBeVisible();
}

test("calling the next patient moves them to Currently in Consultation and advances the queue", async ({
  page,
}) => {
  const suffix = Date.now();
  const doctorEmail = `doctor-e2e-${suffix}@example.com`;
  const doctorPassword = "doctor-password123";

  // Admin creates a throwaway doctor account for this test.
  await loginAsAdmin(page);
  await createDoctorAccount(page, doctorEmail, doctorPassword);

  // Switch to the doctor to drain any patients left waiting by other e2e
  // specs, so our own booking is guaranteed to land at position 1 (the
  // call-next button only ever shows for the true front of the queue).
  // Draining requires a doctor session now that call-next is role-gated.
  await logout(page);
  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);

  let drain = await page.request.post("http://localhost:8000/api/queue/call-next");
  while (drain.ok()) {
    drain = await page.request.post("http://localhost:8000/api/queue/call-next");
  }

  // Switch back to admin to book the two test patients.
  await logout(page);
  await loginAsAdmin(page);

  const patientA = `Dana E2E ${suffix}`;
  const patientB = `Eli E2E ${suffix}`;
  await bookPatient(page, patientA, "1990-04-12", "Persistent cough");
  await bookPatient(page, patientB, "1985-01-01", "Follow-up");

  // Switch to the doctor again to drive the queue UI.
  await logout(page);
  await login(page, doctorEmail, doctorPassword);
  await expect(page).toHaveURL(/\/queue$/);

  const rowA = page.getByRole("row", { name: new RegExp(patientA) });
  await expect(rowA).toBeVisible();

  await rowA.getByRole("button", { name: /call into consultation/i }).click();

  // Dana moves to the "Currently in Consultation" section.
  await expect(page.getByRole("row", { name: new RegExp(`${patientA}.*Persistent cough`) })).toBeVisible();

  // Eli is now at position 1 in the waiting table and has the call-next button.
  const rowB = page.getByRole("row", { name: new RegExp(patientB) });
  await expect(rowB).toBeVisible();
  await expect(rowB).toContainText("1");
  await expect(rowB.getByRole("button", { name: /call into consultation/i })).toBeVisible();
});
