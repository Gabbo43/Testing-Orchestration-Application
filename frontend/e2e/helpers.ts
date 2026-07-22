import { expect, type Page } from "@playwright/test";

export const BOOTSTRAP_ADMIN_EMAIL = "admin@opdvertex.com";
export const BOOTSTRAP_ADMIN_PASSWORD = "dev-admin-password";

export const SEED_DOCTOR_EMAIL = "doctor@opdvertex.com";
export const SEED_DOCTOR_PASSWORD = "dev-doctor-password";

export const SEED_PATIENT_EMAIL = "patient@opdvertex.com";
export const SEED_PATIENT_PASSWORD = "dev-patient-password";

export async function login(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /log in/i }).click();
}

export async function loginAsAdmin(page: Page) {
  await login(page, BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD);
  await expect(page).toHaveURL(/\/$/);
}

export async function createDoctorAccount(
  page: Page,
  email: string,
  password: string,
  fullName?: string
) {
  // Assumes an authenticated admin session is already active on `page`.
  const response = await page.request.post("http://localhost:8000/api/auth/users", {
    data: { email, password, role: "doctor", full_name: fullName ?? null },
  });
  if (!response.ok()) {
    throw new Error(`Failed to create doctor account: ${response.status()}`);
  }
}

// Tomorrow, so a slot is always within clinic hours regardless of what time
// the test happens to run.
export function tomorrowIso(): string {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  // Local calendar-date components, not toISOString() - see the same fix in
  // HomeTab.tsx/BookPatientTab.tsx/BookingTab.tsx for why.
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

// Fills the Doctor/Date/Time trio shared by the admin and patient booking
// forms (same field ids on both), picking the first open slot rather than
// matching on formatted time text, which is timezone/locale-dependent.
export async function pickDoctorDateAndTime(page: Page, doctorLabel: string, dateStr: string) {
  await page.getByLabel("Doctor").selectOption({ label: doctorLabel });
  await page.getByLabel("Date", { exact: true }).fill(dateStr);
  const timeSelect = page.getByLabel("Time");
  await expect(timeSelect.locator("option")).not.toHaveCount(1);
  await timeSelect.selectOption({ index: 1 });
}

export async function logout(page: Page) {
  await page.request.post("http://localhost:8000/api/auth/logout");
}

export async function registerPatient(
  page: Page,
  email: string,
  password: string,
  fullName = "E2E Patient",
  dateOfBirth = "1990-01-01"
) {
  await page.goto("/register");
  await page.getByLabel("Full name").fill(fullName);
  await page.getByLabel("Date of birth").fill(dateOfBirth);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /^register$/i }).click();
  await expect(page).toHaveURL(/\/patient$/);
}
