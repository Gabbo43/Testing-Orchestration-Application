import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import BookingTab from "../BookingTab";
import * as api from "../../../api/client";

// Always in the future: the booking forms reject dates before today (min={today}).
const VISIT_DATE = `${new Date().getFullYear() + 1}-08-03`;
const SLOT = `${VISIT_DATE}T09:00:00Z`;

describe("BookingTab", () => {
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

  async function chooseDoctorDateAndTime(user: ReturnType<typeof userEvent.setup>) {
    await user.selectOptions(await screen.findByLabelText("Doctor"), "d1");
    await user.type(screen.getByLabelText("Date"), VISIT_DATE);
    await user.selectOptions(
      await screen.findByLabelText("Time"),
      SLOT
    );
  }

  it("submits the doctor, date, and time and shows a confirmation", async () => {
    const createSpy = vi.spyOn(api, "createMyBooking").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Jane Doe",
      doctor_id: "d1",
      doctor_full_name: "Dr. Smith",
      scheduled_at: SLOT,
      reason_for_visit: "Persistent cough",
      status: "scheduled",
      booked_at: "2026-07-02T09:00:00Z",
    });

    const user = userEvent.setup();
    render(<BookingTab />);

    await chooseDoctorDateAndTime(user);
    await user.type(screen.getByLabelText(/reason for visit/i), "Persistent cough");
    await user.click(screen.getByRole("button", { name: /^book$/i }));

    expect(createSpy).toHaveBeenCalledWith({
      doctor_id: "d1",
      scheduled_at: SLOT,
      reason_for_visit: "Persistent cough",
    });
    const confirmation = await screen.findByText("Booked with", { exact: false });
    expect(confirmation).toHaveTextContent("Dr. Smith");
  });

  it("shows an error alert when booking fails", async () => {
    vi.spyOn(api, "createMyBooking").mockRejectedValue(
      new api.ApiError("No profile linked to user.")
    );

    const user = userEvent.setup();
    render(<BookingTab />);

    await chooseDoctorDateAndTime(user);
    await user.type(screen.getByLabelText(/reason for visit/i), "Checkup");
    await user.click(screen.getByRole("button", { name: /^book$/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("No profile linked to user.");
  });
});
