import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import RequireRole from "../RequireRole";
import * as api from "../../api/client";

function renderGuarded(role: string) {
  return render(
    <MemoryRouter initialEntries={["/"]}>
      <Routes>
        <Route
          path="/"
          element={
            <RequireRole role={role}>
              <div>Protected Content</div>
            </RequireRole>
          }
        />
        <Route path="/login" element={<div>Login Page</div>} />
        <Route path="/queue" element={<div>Queue Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("RequireRole", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("redirects to /login when unauthenticated", async () => {
    vi.spyOn(api, "getCurrentUser").mockRejectedValue(new api.ApiError("Not authenticated"));
    renderGuarded("admin");

    expect(await screen.findByText("Login Page")).toBeInTheDocument();
  });

  it("redirects to the user's own dashboard when the role doesn't match", async () => {
    vi.spyOn(api, "getCurrentUser").mockResolvedValue({ email: "doc@example.com", role: "doctor" });
    renderGuarded("admin");

    expect(await screen.findByText("Queue Page")).toBeInTheDocument();
  });

  it("renders the protected content when the role matches", async () => {
    vi.spyOn(api, "getCurrentUser").mockResolvedValue({
      email: "admin@example.com",
      role: "admin",
    });
    renderGuarded("admin");

    expect(await screen.findByText("Protected Content")).toBeInTheDocument();
  });
});
