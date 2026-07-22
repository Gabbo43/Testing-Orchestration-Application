import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import AppointmentsTab from "../AppointmentsTab";
import * as api from "../../../api/client";

const entries = [
  {
    booking_id: "b1",
    patient_id: "p1",
    full_name: "Alice",
    doctor_id: "d1",
    doctor_full_name: "Dr. Smith",
    scheduled_at: "2026-07-05T09:00:00Z",
    reason_for_visit: "Checkup",
    status: "scheduled",
    booked_at: "2026-07-02T09:00:00Z",
  },
  {
    booking_id: "b2",
    patient_id: "p2",
    full_name: "Bob",
    doctor_id: "d1",
    doctor_full_name: "Dr. Smith",
    scheduled_at: "2026-07-05T09:30:00Z",
    reason_for_visit: "Follow-up",
    status: "in_consultation",
    booked_at: "2026-07-02T09:05:00Z",
  },
];

describe("AppointmentsTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders appointment rows with their status", async () => {
    vi.spyOn(api, "getAppointments").mockResolvedValue({ count: 2, entries });

    render(<AppointmentsTab />);

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Alice");
    expect(rows[1]).toHaveTextContent("scheduled");
    expect(rows[2]).toHaveTextContent("Bob");
    expect(rows[2]).toHaveTextContent("in_consultation");
  });

  it("shows an empty-state message when there are no appointments", async () => {
    vi.spyOn(api, "getAppointments").mockResolvedValue({ count: 0, entries: [] });

    render(<AppointmentsTab />);

    expect(await screen.findByText("No appointments yet.")).toBeInTheDocument();
  });

  it("shows an error alert when the fetch fails", async () => {
    vi.spyOn(api, "getAppointments").mockRejectedValue(
      new api.ApiError("Failed to load appointments.")
    );

    render(<AppointmentsTab />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Failed to load appointments.");
  });
});
