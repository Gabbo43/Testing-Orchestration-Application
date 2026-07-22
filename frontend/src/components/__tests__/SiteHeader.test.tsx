import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import SiteHeader from "../SiteHeader";
import * as api from "../../api/client";

const navigateSpy = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: () => navigateSpy };
});

describe("SiteHeader", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    navigateSpy.mockClear();
  });

  it("calls logout and navigates to /login when clicked", async () => {
    const logoutSpy = vi.spyOn(api, "logout").mockResolvedValue(undefined);
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <SiteHeader />
      </MemoryRouter>
    );

    await user.click(screen.getByRole("button", { name: /log out/i }));

    expect(logoutSpy).toHaveBeenCalledTimes(1);
    expect(navigateSpy).toHaveBeenCalledWith("/login");
  });

  it("still navigates to /login even if the logout request fails", async () => {
    vi.spyOn(api, "logout").mockRejectedValue(new api.ApiError("Network error"));
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <SiteHeader />
      </MemoryRouter>
    );

    await user.click(screen.getByRole("button", { name: /log out/i }));

    expect(navigateSpy).toHaveBeenCalledWith("/login");
  });
});
