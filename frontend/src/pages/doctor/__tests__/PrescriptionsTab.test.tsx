import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import PrescriptionsTab from "../PrescriptionsTab";
import * as api from "../../../api/client";

const entries: api.PrescriptionSummaryOut[] = [
  {
    booking_id: "b1",
    full_name: "Alice",
    prescription_status: "draft",
    medications: ["Paracetamol 500mg PRN"],
    sent_at: null,
  },
  {
    booking_id: "b2",
    full_name: "Bob",
    prescription_status: "approved",
    medications: ["Ibuprofen 200mg PRN"],
    sent_at: "2026-07-02T09:10:00Z",
  },
];

function renderPrescriptionsTab() {
  return render(
    <MemoryRouter>
      <PrescriptionsTab />
    </MemoryRouter>
  );
}

describe("PrescriptionsTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders prescription rows with status and sent state", async () => {
    vi.spyOn(api, "getPrescriptions").mockResolvedValue({ count: 2, entries });

    renderPrescriptionsTab();

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Alice");
    expect(rows[1]).toHaveTextContent("draft");
    expect(rows[1]).toHaveTextContent("Not sent");
    expect(rows[2]).toHaveTextContent("Bob");
    expect(rows[2]).toHaveTextContent("approved");
  });

  it("shows an empty-state message when there are no prescriptions", async () => {
    vi.spyOn(api, "getPrescriptions").mockResolvedValue({ count: 0, entries: [] });

    renderPrescriptionsTab();

    expect(await screen.findByText("No prescriptions yet.")).toBeInTheDocument();
  });

  it("links each row to its consultation detail page", async () => {
    vi.spyOn(api, "getPrescriptions").mockResolvedValue({ count: 1, entries: [entries[0]] });

    renderPrescriptionsTab();

    const link = await screen.findByRole("link", { name: /open/i });
    expect(link).toHaveAttribute("href", "/consultation/b1");
  });
});
