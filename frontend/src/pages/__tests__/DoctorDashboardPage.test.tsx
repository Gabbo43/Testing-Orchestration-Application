import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import DoctorDashboardPage from "../DoctorDashboardPage";
import * as api from "../../api/client";

function renderPage() {
  return render(
    <MemoryRouter>
      <DoctorDashboardPage />
    </MemoryRouter>
  );
}

function mockAllTabData() {
  vi.spyOn(api, "getAppointmentsForDay").mockResolvedValue({ count: 0, entries: [] });
  vi.spyOn(api, "getConsultations").mockResolvedValue({ count: 0, entries: [] });
  vi.spyOn(api, "getAppointments").mockResolvedValue({ count: 0, entries: [] });
  vi.spyOn(api, "getPrescriptions").mockResolvedValue({ count: 0, entries: [] });
  vi.spyOn(api, "getPatients").mockResolvedValue({ count: 0, entries: [] });
}

describe("DoctorDashboardPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows all four tabs, with Home active by default", async () => {
    mockAllTabData();
    renderPage();

    const tabs = await screen.findAllByRole("tab");
    expect(tabs.map((tab) => tab.textContent)).toEqual([
      "Home",
      "Appointments",
      "Prescriptions",
      "Patients",
    ]);
    expect(screen.getByRole("tab", { name: "Home" })).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByText("No patients in consultation.")).toBeInTheDocument();
  });

  it("switches to the Appointments panel without navigating away, and back", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    renderPage();

    await screen.findByText("No patients in consultation."); // Home has loaded

    await user.click(screen.getByRole("tab", { name: "Appointments" }));
    expect(await screen.findByText("No appointments yet.")).toBeInTheDocument();
    expect(screen.queryByText("No patients in consultation.")).not.toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Appointments" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
    expect(screen.getByRole("tab", { name: "Home" })).toHaveAttribute("aria-selected", "false");

    await user.click(screen.getByRole("tab", { name: "Home" }));
    expect(await screen.findByText("No patients in consultation.")).toBeInTheDocument();
    expect(screen.queryByText("No appointments yet.")).not.toBeInTheDocument();
  });

  it("switches to the Prescriptions panel", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("tab", { name: "Prescriptions" }));
    expect(await screen.findByText("No prescriptions yet.")).toBeInTheDocument();
  });

  it("switches to the Patients panel", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("tab", { name: "Patients" }));
    expect(await screen.findByText("No patients yet.")).toBeInTheDocument();
  });
});
