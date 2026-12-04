import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import BookPatientTab from "../BookPatientTab";
import * as api from "../../../api/client";

// Always in the future: the booking forms reject dates before today (min={today}).
const VISIT_DATE = `${new Date().getFullYear() + 1}-08-03`;
const SLOT = `${VISIT_DATE}T09:00:00Z`;

describe("BookPatientTab", () => {
  beforeEach(() => {
    vi.spyOn(api, "getDoctors").mockResolvedValue({
      count: 1,
      entries: [{ doctor_id: "d1", full_name: "Dr. Smith" }],
    });
    vi.spyOn(api, "getDoctorAvailability").mockResolvedValue({
      slots: [SLOT],
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  async function fillRequiredFields(user: ReturnType<typeof userEvent.setup>) {
    await user.type(screen.getByLabelText("Full name"), "Jane Doe");
    await user.type(screen.getByLabelText("Date of birth"), "1990-04-12");
    await user.type(screen.getByLabelText("Reason for visit"), "Cough");
  }

  async function chooseDoctorDateAndTime(user: ReturnType<typeof userEvent.setup>) {
    await user.selectOptions(await screen.findByLabelText("Doctor"), "d1");
    await user.type(screen.getByLabelText("Date"), VISIT_DATE);
    await user.selectOptions(
      await screen.findByLabelText("Time"),
      SLOT
    );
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
    await chooseDoctorDateAndTime(user);
    await user.click(screen.getByRole("button", { name: /book patient/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Please provide a phone number or an email address."
    );
    expect(createBookingSpy).not.toHaveBeenCalled();
  });

  it("submits the booking and displays the returned confirmation", async () => {
    vi.spyOn(api, "createBooking").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Jane Doe",
      doctor_id: "d1",
      doctor_full_name: "Dr. Smith",
      scheduled_at: SLOT,
      reason_for_visit: "Cough",
      status: "scheduled",
      booked_at: "2026-07-02T09:00:00Z",
    });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <BookPatientTab />
      </MemoryRouter>
    );

    await fillRequiredFields(user);
    await user.type(screen.getByLabelText("Phone"), "+1-555-0100");
    await chooseDoctorDateAndTime(user);
    await user.click(screen.getByRole("button", { name: /book patient/i }));

    await waitFor(() => {
      expect(api.createBooking).toHaveBeenCalledWith({
        full_name: "Jane Doe",
        date_of_birth: "1990-04-12",
        contact_phone: "+1-555-0100",
        contact_email: null,
        doctor_id: "d1",
        scheduled_at: SLOT,
        reason_for_visit: "Cough",
      });
    });
    const confirmation = await screen.findByText("Booked with", { exact: false });
    expect(confirmation).toHaveTextContent("Dr. Smith");
  });
});
