import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import QueuePage from "../QueuePage";
import * as api from "../../api/client";

const waitingEntries = [
  {
    booking_id: "b1",
    patient_id: "p1",
    full_name: "Alice",
    reason_for_visit: "Checkup",
    status: "waiting",
    booked_at: "2026-07-02T09:00:00Z",
    queue_position: 1,
  },
  {
    booking_id: "b2",
    patient_id: "p2",
    full_name: "Bob",
    reason_for_visit: "Follow-up",
    status: "waiting",
    booked_at: "2026-07-02T09:05:00Z",
    queue_position: 2,
  },
];

function mockEmptyConsultations() {
  return vi.spyOn(api, "getConsultations").mockResolvedValue({ count: 0, entries: [] });
}

function renderQueuePage() {
  return render(
    <MemoryRouter>
      <QueuePage />
    </MemoryRouter>
  );
}

describe("QueuePage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders queue rows in the given order", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({ count: 2, entries: waitingEntries });
    mockEmptyConsultations();

    renderQueuePage();

    const rows = await screen.findAllByRole("row");
    // rows[0] is the header row
    expect(rows[1]).toHaveTextContent("Alice");
    expect(rows[2]).toHaveTextContent("Bob");
  });

  it("shows an empty-queue message when there are no waiting patients", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({ count: 0, entries: [] });
    mockEmptyConsultations();

    renderQueuePage();

    expect(await screen.findByText("No patients waiting.")).toBeInTheDocument();
  });

  it("shows a call-into-consultation button only on the front-of-queue row", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({ count: 2, entries: waitingEntries });
    mockEmptyConsultations();

    renderQueuePage();

    const rows = await screen.findAllByRole("row");
    expect(
      within(rows[1]).getByRole("button", { name: /call into consultation/i })
    ).toBeInTheDocument();
    expect(
      within(rows[2]).queryByRole("button", { name: /call into consultation/i })
    ).not.toBeInTheDocument();
  });

  it("calls callNextPatient and reloads both lists when the button is clicked", async () => {
    const getQueueSpy = vi
      .spyOn(api, "getQueue")
      .mockResolvedValue({ count: 2, entries: waitingEntries });
    const getConsultationsSpy = mockEmptyConsultations();
    const callNextSpy = vi.spyOn(api, "callNextPatient").mockResolvedValue({
      booking_id: "b1",
      patient_id: "p1",
      full_name: "Alice",
      reason_for_visit: "Checkup",
      status: "in_consultation",
      called_at: "2026-07-02T09:10:00Z",
    });

    const user = userEvent.setup();
    renderQueuePage();

    const button = await screen.findByRole("button", { name: /call into consultation/i });
    const callsBefore = getQueueSpy.mock.calls.length;
    await user.click(button);

    await waitFor(() => expect(callNextSpy).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(getQueueSpy.mock.calls.length).toBeGreaterThan(callsBefore));
    expect(getConsultationsSpy.mock.calls.length).toBeGreaterThan(1);
  });

  it("renders the Currently in Consultation section from getConsultations", async () => {
    vi.spyOn(api, "getQueue").mockResolvedValue({ count: 0, entries: [] });
    vi.spyOn(api, "getConsultations").mockResolvedValue({
      count: 1,
      entries: [
        {
          booking_id: "b3",
          patient_id: "p3",
          full_name: "Carol",
          reason_for_visit: "Annual physical",
          status: "in_consultation",
          called_at: "2026-07-02T09:15:00Z",
        },
      ],
    });

    renderQueuePage();

    expect(await screen.findByText("Carol")).toBeInTheDocument();
  });
});
