import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import PrescriptionsTab from "../PrescriptionsTab";
import * as api from "../../../api/client";

describe("PrescriptionsTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows an empty state when there are no prescriptions", async () => {
    vi.spyOn(api, "getMyPrescriptions").mockResolvedValue({ count: 0, entries: [] });

    render(<PrescriptionsTab />);

    expect(await screen.findByText("No prescriptions yet.")).toBeInTheDocument();
  });

  it("renders prescriptions with doctor, diagnosis, and medications", async () => {
    vi.spyOn(api, "getMyPrescriptions").mockResolvedValue({
      count: 2,
      entries: [
        {
          booking_id: "b1",
          doctor_full_name: "Dr. Smith",
          scheduled_at: "2026-07-02T09:00:00Z",
          diagnosis: "Viral URI",
          medications: ["Paracetamol 500mg PRN"],
          approved_at: "2026-07-02T09:10:00Z",
          sent_at: "2026-07-02T09:15:00Z",
        },
        {
          booking_id: "b2",
          doctor_full_name: "Dr. Jones",
          scheduled_at: "2026-06-01T09:00:00Z",
          diagnosis: "Seasonal allergies",
          medications: [],
          approved_at: "2026-06-01T09:10:00Z",
          sent_at: null,
        },
      ],
    });

    render(<PrescriptionsTab />);

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Dr. Smith");
    expect(rows[1]).toHaveTextContent("Viral URI");
    expect(rows[1]).toHaveTextContent("Paracetamol 500mg PRN");
    expect(rows[2]).toHaveTextContent("Dr. Jones");
    expect(rows[2]).toHaveTextContent("Seasonal allergies");
    expect(rows[2]).toHaveTextContent("None suggested");
    expect(rows[2]).toHaveTextContent("Not sent");
  });

  it("shows an error alert when the fetch fails", async () => {
    vi.spyOn(api, "getMyPrescriptions").mockRejectedValue(
      new api.ApiError("Failed to load your prescriptions.")
    );

    render(<PrescriptionsTab />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Failed to load your prescriptions."
    );
  });
});
