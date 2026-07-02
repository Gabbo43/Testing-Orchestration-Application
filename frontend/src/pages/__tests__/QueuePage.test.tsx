import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import QueuePage from "../QueuePage";
import * as api from "../../api/client";

describe("QueuePage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders queue rows in the given order", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({
      count: 2,
      entries: [
        {
          booking_id: "b1",
          patient_id: "p1",
          full_name: "Alice",
          reason_for_visit: "Checkup",
          status: "waiting",
          booked_at: "2026-07-02T09:00:00Z",
          queue_position: 1,
        },
        {
          booking_id: "b2",
          patient_id: "p2",
          full_name: "Bob",
          reason_for_visit: "Follow-up",
          status: "waiting",
          booked_at: "2026-07-02T09:05:00Z",
          queue_position: 2,
        },
      ],
    });

    render(
      <MemoryRouter>
        <QueuePage />
      </MemoryRouter>
    );

    const rows = await screen.findAllByRole("row");
    // rows[0] is the header row
    expect(rows[1]).toHaveTextContent("Alice");
    expect(rows[2]).toHaveTextContent("Bob");
  });

  it("shows an empty-queue message when there are no waiting patients", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({ count: 0, entries: [] });

    render(
      <MemoryRouter>
        <QueuePage />
      </MemoryRouter>
    );

    expect(await screen.findByText("No patients waiting.")).toBeInTheDocument();
  });
});
