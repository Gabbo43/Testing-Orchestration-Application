import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import PatientRegisterPage from "../PatientRegisterPage";
import * as api from "../../api/client";

const navigateSpy = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: () => navigateSpy };
});

describe("PatientRegisterPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    navigateSpy.mockClear();
  });

  async function fillAndSubmit(user: ReturnType<typeof userEvent.setup>, email: string, password: string) {
    await user.type(screen.getByLabelText("Full name"), "Jane Doe");
    await user.type(screen.getByLabelText("Date of birth"), "1990-04-12");
    await user.type(screen.getByLabelText("Email"), email);
    await user.type(screen.getByLabelText("Password"), password);
    await user.click(screen.getByRole("button", { name: /register/i }));
  }

  it("shows an error and does not navigate on duplicate email", async () => {
    vi.spyOn(api, "registerPatient").mockRejectedValue(
      new api.ApiError("An account with email jane@example.com already exists.")
    );
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <PatientRegisterPage />
      </MemoryRouter>
    );

    await fillAndSubmit(user, "jane@example.com", "password123");

    expect(await screen.findByRole("alert")).toHaveTextContent("already exists");
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it("navigates to /patient on successful registration", async () => {
    vi.spyOn(api, "registerPatient").mockResolvedValue({
      email: "jane@example.com",
      role: "patient",
    });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <PatientRegisterPage />
      </MemoryRouter>
    );

    await fillAndSubmit(user, "jane@example.com", "password123");

    await waitFor(() => expect(navigateSpy).toHaveBeenCalledWith("/patient"));
  });
});
