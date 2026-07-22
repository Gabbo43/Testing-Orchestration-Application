import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import PatientDashboardPage from "../PatientDashboardPage";
import * as api from "../../api/client";

function mockAllTabData() {
  vi.spyOn(api, "getMyBookings").mockResolvedValue({ count: 0, entries: [] });
  vi.spyOn(api, "getMyProfile").mockResolvedValue(null);
  vi.spyOn(api, "getMyPrescriptions").mockResolvedValue({ count: 0, entries: [] });
}

describe("PatientDashboardPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows all four tabs, with Dashboard active by default", async () => {
    mockAllTabData();
    render(<PatientDashboardPage />);

    const tabs = await screen.findAllByRole("tab");
    expect(tabs.map((tab) => tab.textContent)).toEqual([
      "Dashboard",
      "Registration",
      "Booking",
      "Prescriptions",
    ]);
    expect(screen.getByRole("tab", { name: "Dashboard" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
    expect(await screen.findByText("No bookings yet.")).toBeInTheDocument();
  });

  it("switches to the Registration panel, and back", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    render(<PatientDashboardPage />);

    await screen.findByText("No bookings yet.");

    await user.click(screen.getByRole("tab", { name: "Registration" }));
    expect(await screen.findByText("No profile on file yet.")).toBeInTheDocument();
    expect(screen.queryByText("No bookings yet.")).not.toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Registration" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
    expect(screen.getByRole("tab", { name: "Dashboard" })).toHaveAttribute(
      "aria-selected",
      "false"
    );

    await user.click(screen.getByRole("tab", { name: "Dashboard" }));
    expect(await screen.findByText("No bookings yet.")).toBeInTheDocument();
  });

  it("switches to the Booking panel", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    render(<PatientDashboardPage />);

    await user.click(screen.getByRole("tab", { name: "Booking" }));
    expect(await screen.findByLabelText(/reason for visit/i)).toBeInTheDocument();
  });

  it("switches to the Prescriptions panel", async () => {
    mockAllTabData();
    const user = userEvent.setup();
    render(<PatientDashboardPage />);

    await user.click(screen.getByRole("tab", { name: "Prescriptions" }));
    expect(await screen.findByText("No prescriptions yet.")).toBeInTheDocument();
  });
});
