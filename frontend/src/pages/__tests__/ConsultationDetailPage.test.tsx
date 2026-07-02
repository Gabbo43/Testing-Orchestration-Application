import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ConsultationDetailPage from "../ConsultationDetailPage";
import * as api from "../../api/client";

const booking = {
  booking_id: "b1",
  patient_id: "p1",
  full_name: "Jane Doe",
  reason_for_visit: "Persistent cough",
  status: "in_consultation",
  booked_at: "2026-07-02T09:00:00Z",
};

const fakeNote = {
  booking_id: "b1",
  history: "3-day cough.",
  examination: "Chest clear.",
  diagnosis: "Viral URI.",
  medications: ["Paracetamol 500mg PRN"],
  created_at: "2026-07-02T09:05:00Z",
  updated_at: "2026-07-02T09:05:00Z",
};

class FakeMediaRecorder {
  static instances: FakeMediaRecorder[] = [];
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  mimeType = "audio/webm";
  stream: MediaStream;

  constructor(stream: MediaStream) {
    this.stream = stream;
    FakeMediaRecorder.instances.push(this);
  }

  start() {}

  stop() {
    this.ondataavailable?.({ data: new Blob(["fake-audio-chunk"]) });
    this.onstop?.();
  }
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/consultation/b1"]}>
      <Routes>
        <Route path="/consultation/:bookingId" element={<ConsultationDetailPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe("ConsultationDetailPage", () => {
  beforeEach(() => {
    FakeMediaRecorder.instances = [];
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);
    vi.stubGlobal("navigator", {
      ...navigator,
      mediaDevices: {
        getUserMedia: vi.fn().mockResolvedValue({
          getTracks: () => [{ stop: vi.fn() }],
        }),
      },
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("shows the booking header and 'No transcript yet' when none exists", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue(null);
    vi.spyOn(api, "getNote").mockResolvedValue(null);

    renderPage();

    expect(await screen.findByText("Jane Doe", { exact: false })).toBeInTheDocument();
    expect(await screen.findByText("No transcript yet.")).toBeInTheDocument();
    expect(await screen.findByText("No note yet.")).toBeInTheDocument();
  });

  it("shows an existing transcript when one already exists", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    // Note already exists too, so the self-heal auto-generation path (a
    // transcript with no note yet) doesn't fire in this test.
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNote);

    renderPage();

    expect(await screen.findByText("Existing transcript text.")).toBeInTheDocument();
  });

  it("records and uploads audio, then displays the returned transcript", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue(null);
    vi.spyOn(api, "getNote").mockResolvedValue(null);
    const postTranscriptSpy = vi.spyOn(api, "postTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Transcribed text.",
      created_at: "2026-07-02T09:05:00Z",
      updated_at: "2026-07-02T09:05:00Z",
    });
    vi.spyOn(api, "postNote").mockResolvedValue(fakeNote);

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /start recording/i }));
    expect(await screen.findByText("Recording...")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /stop recording/i }));

    await waitFor(() => {
      expect(postTranscriptSpy).toHaveBeenCalledWith("b1", expect.any(Blob));
    });
    expect(await screen.findByText("Transcribed text.")).toBeInTheDocument();
  });

  it("auto-generates a note after transcript upload, with no button click", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue(null);
    vi.spyOn(api, "getNote").mockResolvedValue(null);
    vi.spyOn(api, "postTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Transcribed text.",
      created_at: "2026-07-02T09:05:00Z",
      updated_at: "2026-07-02T09:05:00Z",
    });
    const postNoteSpy = vi.spyOn(api, "postNote").mockResolvedValue(fakeNote);

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /start recording/i }));
    await user.click(screen.getByRole("button", { name: /stop recording/i }));

    await waitFor(() => {
      expect(postNoteSpy).toHaveBeenCalledWith("b1");
    });
    expect(await screen.findByText("Viral URI.")).toBeInTheDocument();
    expect(await screen.findByText("Paracetamol 500mg PRN")).toBeInTheDocument();
  });

  it("auto-generates a note on mount when a transcript exists but no note yet", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(null);
    const postNoteSpy = vi.spyOn(api, "postNote").mockResolvedValue(fakeNote);

    renderPage();

    await waitFor(() => {
      expect(postNoteSpy).toHaveBeenCalledWith("b1");
    });
    expect(await screen.findByText("Viral URI.")).toBeInTheDocument();
  });

  it("shows an existing note without re-generating", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNote);
    const postNoteSpy = vi.spyOn(api, "postNote");

    renderPage();

    expect(await screen.findByText("Viral URI.")).toBeInTheDocument();
    expect(postNoteSpy).not.toHaveBeenCalled();
  });
});
