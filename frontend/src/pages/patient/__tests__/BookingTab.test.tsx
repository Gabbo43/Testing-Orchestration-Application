import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import BookingTab from "../BookingTab";
import * as api from "../../../api/client";

describe("BookingTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("submits the reason and shows a queue position confirmation", async () => {
    const createSpy = vi.spyOn(api, "createMyBooking").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Jane Doe",
      reason_for_visit: "Persistent cough",
      status: "waiting",
      booked_at: "2026-07-02T09:00:00Z",
      queue_position: 3,
    });

    const user = userEvent.setup();
    render(<BookingTab />);

    await user.type(screen.getByLabelText(/reason for visit/i), "Persistent cough");
    await user.click(screen.getByRole("button", { name: /^book$/i }));

    expect(createSpy).toHaveBeenCalledWith({ reason_for_visit: "Persistent cough" });
    expect(await screen.findByText(/queue position/i)).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("shows an error alert when booking fails", async () => {
    vi.spyOn(api, "createMyBooking").mockRejectedValue(
      new api.ApiError("No profile linked to user.")
    );

    const user = userEvent.setup();
    render(<BookingTab />);

    await user.type(screen.getByLabelText(/reason for visit/i), "Checkup");
    await user.click(screen.getByRole("button", { name: /^book$/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("No profile linked to user.");
  });
});
