import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import DashboardTab from "../DashboardTab";
import * as api from "../../../api/client";

describe("DashboardTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows an empty state when there are no bookings", async () => {
    vi.spyOn(api, "getMyBookings").mockResolvedValue({ count: 0, entries: [] });

    render(<DashboardTab />);

    expect(await screen.findByText("No bookings yet.")).toBeInTheDocument();
  });

  it("renders bookings with doctor and scheduled time", async () => {
    vi.spyOn(api, "getMyBookings").mockResolvedValue({
      count: 2,
      entries: [
        {
          booking_id: "b1",
          doctor_full_name: "Dr. Smith",
          scheduled_at: "2026-08-03T09:00:00Z",
          reason_for_visit: "Cough",
          status: "scheduled",
          booked_at: "2026-07-02T09:00:00Z",
        },
        {
          booking_id: "b2",
          doctor_full_name: "Dr. Jones",
          scheduled_at: "2026-06-01T09:00:00Z",
          reason_for_visit: "Follow-up",
          status: "completed",
          booked_at: "2026-06-01T09:00:00Z",
        },
      ],
    });

    render(<DashboardTab />);

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Dr. Smith");
    expect(rows[1]).toHaveTextContent("Cough");
    expect(rows[2]).toHaveTextContent("Dr. Jones");
    expect(rows[2]).toHaveTextContent("Follow-up");
  });
});
