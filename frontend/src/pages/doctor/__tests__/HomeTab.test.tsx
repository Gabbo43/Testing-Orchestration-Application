import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import HomeTab from "../HomeTab";
import * as api from "../../../api/client";

const scheduledAlice = {
  booking_id: "b1",
  patient_id: "p1",
  full_name: "Alice",
  doctor_id: "d1",
  doctor_full_name: "Dr. Smith",
  scheduled_at: "2026-08-03T09:00:00Z",
  reason_for_visit: "Checkup",
  status: "scheduled",
  booked_at: "2026-07-02T09:00:00Z",
};

function mockEmptyConsultations() {
  return vi.spyOn(api, "getConsultations").mockResolvedValue({ count: 0, entries: [] });
}

function mockEmptyWeek() {
  return vi.spyOn(api, "getAppointmentsForDay").mockResolvedValue({ count: 0, entries: [] });
}

function renderHomeTab() {
  return render(
    <MemoryRouter>
      <HomeTab />
    </MemoryRouter>
  );
}

describe("HomeTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders an appointment in its scheduled slot with a Start button", async () => {
    const spy = mockEmptyWeek();
    spy.mockResolvedValueOnce({ count: 1, entries: [scheduledAlice] });
    mockEmptyConsultations();

    renderHomeTab();

    expect(await screen.findByText("Alice")).toBeInTheDocument();
    expect(screen.getByText("09:00")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /start/i })).toBeInTheDocument();
  });

  it("shows an empty calendar and empty-consultations message when nothing is scheduled", async () => {
    mockEmptyWeek();
    mockEmptyConsultations();

    renderHomeTab();

    expect(await screen.findByText("No patients in consultation.")).toBeInTheDocument();
    expect(screen.getByText("09:00")).toBeInTheDocument();
  });

  it("starts a consultation and reloads the calendar", async () => {
    const spy = mockEmptyWeek();
    spy.mockResolvedValueOnce({ count: 1, entries: [scheduledAlice] });
    mockEmptyConsultations();
    const startSpy = vi.spyOn(api, "startConsultation").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Alice",
      reason_for_visit: "Checkup",
      status: "in_consultation",
      scheduled_at: "2026-08-03T09:00:00Z",
      called_at: "2026-07-02T09:10:00Z",
    });

    const user = userEvent.setup();
    renderHomeTab();

    const button = await screen.findByRole("button", { name: /start/i });
    const callsBefore = spy.mock.calls.length;
    await user.click(button);

    await waitFor(() => expect(startSpy).toHaveBeenCalledWith("b1"));
    await waitFor(() => expect(spy.mock.calls.length).toBeGreaterThan(callsBefore));
  });

  it("renders the Currently in Consultation section from getConsultations", async () => {
    mockEmptyWeek();
    vi.spyOn(api, "getConsultations").mockResolvedValue({
      count: 1,
      entries: [
        {
          booking_id: "b3",
          patient_id: "p3",
          full_name: "Carol",
          reason_for_visit: "Annual physical",
          scheduled_at: "2026-07-02T09:15:00Z",
          called_at: "2026-07-02T09:15:00Z",
          status: "in_consultation",
        },
      ],
    });

    renderHomeTab();

    expect(await screen.findByText("Carol")).toBeInTheDocument();
  });
});
