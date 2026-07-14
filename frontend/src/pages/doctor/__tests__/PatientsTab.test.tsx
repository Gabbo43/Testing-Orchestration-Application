import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import PatientsTab from "../PatientsTab";
import * as api from "../../../api/client";

const entries: api.PatientOut[] = [
  {
    patient_id: "p1",
    full_name: "Alice",
    date_of_birth: "1990-01-01",
    contact_phone: "+1-555-0100",
    contact_email: null,
  },
  {
    patient_id: "p2",
    full_name: "Bob",
    date_of_birth: "1985-01-01",
    contact_phone: null,
    contact_email: "bob@example.com",
  },
];

describe("PatientsTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders patient rows", async () => {
    vi.spyOn(api, "getPatients").mockResolvedValue({ count: 2, entries });

    render(<PatientsTab />);

    const rows = await screen.findAllByRole("row");
    expect(rows[1]).toHaveTextContent("Alice");
    expect(rows[1]).toHaveTextContent("1990-01-01");
    expect(rows[1]).toHaveTextContent("+1-555-0100");
    expect(rows[2]).toHaveTextContent("Bob");
    expect(rows[2]).toHaveTextContent("bob@example.com");
  });

  it("shows an empty-state message when there are no patients", async () => {
    vi.spyOn(api, "getPatients").mockResolvedValue({ count: 0, entries: [] });

    render(<PatientsTab />);

    expect(await screen.findByText("No patients yet.")).toBeInTheDocument();
  });
});
