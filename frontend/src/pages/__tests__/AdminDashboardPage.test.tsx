import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import AdminDashboardPage from "../AdminDashboardPage";

function renderPage() {
  return render(
    <MemoryRouter>
      <AdminDashboardPage />
    </MemoryRouter>
  );
}

describe("AdminDashboardPage", () => {
  it("shows both tabs, with Book Patient active by default", async () => {
    renderPage();

    const tabs = await screen.findAllByRole("tab");
    expect(tabs.map((tab) => tab.textContent)).toEqual(["Book Patient", "Accounts"]);
    expect(screen.getByRole("tab", { name: "Book Patient" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
    expect(screen.getByLabelText("Full name")).toBeInTheDocument();
  });

  it("switches to the Accounts panel, and back", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("tab", { name: "Accounts" }));
    expect(screen.getByLabelText("Role")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Book a Patient" })).not.toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Accounts" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
    expect(screen.getByRole("tab", { name: "Book Patient" })).toHaveAttribute(
      "aria-selected",
      "false"
    );

    await user.click(screen.getByRole("tab", { name: "Book Patient" }));
    expect(screen.getByLabelText("Full name")).toBeInTheDocument();
  });
});
