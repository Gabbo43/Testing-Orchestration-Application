import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import BookPatientTab from "../BookPatientTab";
import * as api from "../../../api/client";

describe("BookPatientTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  async function fillRequiredFields(user: ReturnType<typeof userEvent.setup>) {
    await user.type(screen.getByLabelText("Full name"), "Jane Doe");
    await user.type(screen.getByLabelText("Date of birth"), "1990-04-12");
    await user.type(screen.getByLabelText("Reason for visit"), "Cough");
  }

  it("blocks submission and shows an error when neither phone nor email is provided", async () => {
    const createBookingSpy = vi.spyOn(api, "createBooking");
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <BookPatientTab />
      </MemoryRouter>
    );

    await fillRequiredFields(user);
    await user.click(screen.getByRole("button", { name: /book patient/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Please provide a phone number or an email address."
    );
    expect(createBookingSpy).not.toHaveBeenCalled();
  });

  it("submits the booking and displays the returned queue position", async () => {
    vi.spyOn(api, "createBooking").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Jane Doe",
      reason_for_visit: "Cough",
      status: "waiting",
      booked_at: "2026-07-02T09:00:00Z",
      queue_position: 1,
    });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <BookPatientTab />
      </MemoryRouter>
    );

    await fillRequiredFields(user);
    await user.type(screen.getByLabelText("Phone"), "+1-555-0100");
    await user.click(screen.getByRole("button", { name: /book patient/i }));

    await waitFor(() => {
      expect(api.createBooking).toHaveBeenCalledWith({
        full_name: "Jane Doe",
        date_of_birth: "1990-04-12",
        contact_phone: "+1-555-0100",
        contact_email: null,
        reason_for_visit: "Cough",
      });
    });
    expect(await screen.findByText(/queue position/i)).toBeInTheDocument();
    expect(screen.getByText("1")).toBeInTheDocument();
  });
});
