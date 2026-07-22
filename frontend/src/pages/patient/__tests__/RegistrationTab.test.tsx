import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import RegistrationTab from "../RegistrationTab";
import * as api from "../../../api/client";

describe("RegistrationTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the patient's profile fields", async () => {
    vi.spyOn(api, "getMyProfile").mockResolvedValue({
      patient_id: "p1",
      full_name: "Jane Doe",
      date_of_birth: "1990-04-12",
      contact_phone: "+1-555-0100",
      contact_email: "jane@example.com",
    });

    render(<RegistrationTab />);

    expect(await screen.findByText("Jane Doe")).toBeInTheDocument();
    expect(screen.getByText("1990-04-12")).toBeInTheDocument();
    expect(screen.getByText("+1-555-0100")).toBeInTheDocument();
    expect(screen.getByText("jane@example.com")).toBeInTheDocument();
  });

  it("shows a message when there is no profile on file", async () => {
    vi.spyOn(api, "getMyProfile").mockResolvedValue(null);

    render(<RegistrationTab />);

    expect(await screen.findByText("No profile on file yet.")).toBeInTheDocument();
  });

  it("shows an error alert when the fetch fails", async () => {
    vi.spyOn(api, "getMyProfile").mockRejectedValue(new api.ApiError("Failed to load your profile."));

    render(<RegistrationTab />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Failed to load your profile.");
  });
});
