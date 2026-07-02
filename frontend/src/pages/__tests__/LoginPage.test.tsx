import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import LoginPage from "../LoginPage";
import * as api from "../../api/client";

const navigateSpy = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: () => navigateSpy };
});

describe("LoginPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    navigateSpy.mockClear();
  });

  async function fillAndSubmit(user: ReturnType<typeof userEvent.setup>, email: string, password: string) {
    await user.type(screen.getByLabelText("Email"), email);
    await user.type(screen.getByLabelText("Password"), password);
    await user.click(screen.getByRole("button", { name: /log in/i }));
  }

  it("shows the generic error and does not navigate on failed login", async () => {
    vi.spyOn(api, "login").mockRejectedValue(new api.ApiError("Invalid email or password."));
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );

    await fillAndSubmit(user, "admin@example.com", "wrong-password");

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password.");
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  it("navigates to / for an admin login", async () => {
    vi.spyOn(api, "login").mockResolvedValue({ email: "admin@example.com", role: "admin" });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );

    await fillAndSubmit(user, "admin@example.com", "secret123");

    await waitFor(() => expect(navigateSpy).toHaveBeenCalledWith("/"));
  });

  it("navigates to /queue for a doctor login", async () => {
    vi.spyOn(api, "login").mockResolvedValue({ email: "doc@example.com", role: "doctor" });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );

    await fillAndSubmit(user, "doc@example.com", "secret123");

    await waitFor(() => expect(navigateSpy).toHaveBeenCalledWith("/queue"));
  });
});
