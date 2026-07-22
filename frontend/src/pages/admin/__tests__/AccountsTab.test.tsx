import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import AccountsTab from "../AccountsTab";
import * as api from "../../../api/client";

describe("AccountsTab", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("submits the selected role and full name, and shows a success message", async () => {
    vi.spyOn(api, "createUser").mockResolvedValue({
      id: "u1",
      email: "doc@example.com",
      role: "doctor",
      full_name: "Dr. Jane Smith",
    });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AccountsTab />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText("Email"), "doc@example.com");
    await user.type(screen.getByLabelText("Password"), "password123");
    await user.selectOptions(screen.getByLabelText("Role"), "doctor");
    await user.type(screen.getByLabelText("Full name"), "Dr. Jane Smith");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(api.createUser).toHaveBeenCalledWith({
        email: "doc@example.com",
        password: "password123",
        role: "doctor",
        full_name: "Dr. Jane Smith",
      });
    });
    expect(await screen.findByText(/doc@example.com/)).toBeInTheDocument();
  });

  it("shows an error message when account creation fails", async () => {
    vi.spyOn(api, "createUser").mockRejectedValue(new api.ApiError("Forbidden"));
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AccountsTab />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText("Email"), "doc@example.com");
    await user.type(screen.getByLabelText("Password"), "password123");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Forbidden");
  });
});
