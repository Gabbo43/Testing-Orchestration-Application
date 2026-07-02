import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import PatientDashboardPage from "../PatientDashboardPage";
import * as api from "../../api/client";

function renderDashboard() {
  return render(
    <MemoryRouter>
      <PatientDashboardPage />
    </MemoryRouter>
  );
}

describe("PatientDashboardPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows an empty state when there are no bookings", async () => {
    vi.spyOn(api, "getMyBookings").mockResolvedValue({ count: 0, entries: [] });

    renderDashboard();

    expect(await screen.findByText("No bookings yet.")).toBeInTheDocument();
  });

  it("renders bookings with queue position, and a dash when absent", async () => {
    vi.spyOn(api, "getMyBookings").mockResolvedValue({
      count: 2,
      entries: [
        {
          booking_id: "b1",
          reason_for_visit: "Cough",
          status: "waiting",
          booked_at: "2026-07-02T09:00:00Z",
          queue_position: 2,
        },
        {
          booking_id: "b2",
          reason_for_visit: "Follow-up",
          status: "completed",
          booked_at: "2026-06-01T09:00:00Z",
          queue_position: null,
        },
      ],
    });

    renderDashboard();

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Cough");
    expect(rows[1]).toHaveTextContent("2");
    expect(rows[2]).toHaveTextContent("Follow-up");
    expect(rows[2]).toHaveTextContent("–");
  });
});
