import { test, expect } from "@playwright/test";
import { loginAsAdmin } from "./helpers";

test("booking a patient registers them and assigns a sequential FIFO queue position", async ({
  page,
}) => {
  const suffix = Date.now();
  const patientA = `Alice E2E ${suffix}`;
  const patientB = `Bob E2E ${suffix}`;

  await loginAsAdmin(page);
  await page.getByLabel("Full name").fill(patientA);
  await page.getByLabel("Date of birth").fill("1990-04-12");
  await page.getByLabel("Phone").fill("+1-555-0100");
  await page.getByLabel("Reason for visit").fill("Persistent cough");
  await page.getByRole("button", { name: /book patient/i }).click();

  await expect(page.getByText(/queue position/i)).toBeVisible();
  const positionA = Number(await page.locator("strong").innerText());

  await page.getByRole("link", { name: /view queue/i }).click();
  await expect(page).toHaveURL(/\/queue$/);
  await expect(page.getByRole("row", { name: new RegExp(patientA) })).toBeVisible();

  await page.getByRole("link", { name: /book another patient/i }).click();
  await page.getByLabel("Full name").fill(patientB);
  await page.getByLabel("Date of birth").fill("1985-01-01");
  await page.getByLabel("Email").fill("bob@example.com");
  await page.getByLabel("Reason for visit").fill("Follow-up");
  await page.getByRole("button", { name: /book patient/i }).click();

  await expect(page.getByText(/queue position/i)).toBeVisible();
  const positionB = Number(await page.locator("strong").innerText());
  expect(positionB).toBe(positionA + 1);

  await page.getByRole("link", { name: /view queue/i }).click();
  // Wait for the async queue fetch to render both rows before reading order.
  await expect(page.getByRole("row", { name: new RegExp(patientB) })).toBeVisible();

  const rowTexts = await page.getByRole("row").allInnerTexts();
  const indexA = rowTexts.findIndex((text) => text.includes(patientA));
  const indexB = rowTexts.findIndex((text) => text.includes(patientB));
  expect(indexA).toBeGreaterThanOrEqual(0);
  expect(indexB).toBeGreaterThan(indexA);
});
