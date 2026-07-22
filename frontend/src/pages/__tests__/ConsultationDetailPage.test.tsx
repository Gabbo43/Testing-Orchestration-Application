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
  doctor_id: "d1",
  doctor_full_name: "Dr. Smith",
  scheduled_at: "2026-07-02T09:00:00Z",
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
  suggestions: [],
  prescription_status: "draft" as const,
  approved_at: null,
  sent_at: null,
  sent_to: null,
  generation_ms: 1500,
  created_at: "2026-07-02T09:05:00Z",
  updated_at: "2026-07-02T09:05:00Z",
};

const fakeNoteWithSuggestion = {
  ...fakeNote,
  suggestions: [
    { id: "s1", text: "Consider ordering a Chest X-Ray.", status: "pending" as const },
  ],
};

class FakeMediaRecorder {
  static instances: FakeMediaRecorder[] = [];
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  mimeType = "audio/webm";
  stream: MediaStream;
  private stopped = false;

  constructor(stream: MediaStream) {
    this.stream = stream;
    FakeMediaRecorder.instances.push(this);
  }

  start() {}

  stop() {
    // Guards against the component's real (un-mocked) segment-interval
    // setTimeout firing a second, redundant stop() later - tests trigger
    // stop() directly to simulate a segment interval elapsing without
    // waiting SEGMENT_DURATION_MS of real wall-clock time, but that
    // background timer is still scheduled and would otherwise fire during a
    // later, unrelated test.
    if (this.stopped) return;
    this.stopped = true;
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
      expect(postTranscriptSpy).toHaveBeenCalledWith("b1", expect.any(Blob), false);
    });
    expect(await screen.findByText("Transcribed text.")).toBeInTheDocument();
  });

  it("uploads segments on a rolling interval, appending after the first, and only generates a note after Stop", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue(null);
    vi.spyOn(api, "getNote").mockResolvedValue(null);
    const postTranscriptSpy = vi.spyOn(api, "postTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Segment text.",
      created_at: "2026-07-02T09:05:00Z",
      updated_at: "2026-07-02T09:05:00Z",
    });
    const postNoteSpy = vi.spyOn(api, "postNote").mockResolvedValue(fakeNote);

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /start recording/i }));
    expect(await screen.findByText("Recording...")).toBeInTheDocument();

    // Trigger each segment's recorder directly to simulate its interval
    // elapsing, rather than waiting SEGMENT_DURATION_MS of real time.
    FakeMediaRecorder.instances[0].stop();
    await waitFor(() => {
      expect(postTranscriptSpy).toHaveBeenCalledTimes(1);
    });
    expect(postTranscriptSpy).toHaveBeenNthCalledWith(1, "b1", expect.any(Blob), false);

    await waitFor(() => {
      expect(FakeMediaRecorder.instances).toHaveLength(2);
    });
    FakeMediaRecorder.instances[1].stop();
    await waitFor(() => {
      expect(postTranscriptSpy).toHaveBeenCalledTimes(2);
    });
    expect(postTranscriptSpy).toHaveBeenNthCalledWith(2, "b1", expect.any(Blob), true);

    expect(postNoteSpy).not.toHaveBeenCalled();
    // Still recording - the rolling segments haven't stopped on their own.
    expect(screen.getByText("Recording...")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /stop recording/i }));
    await waitFor(() => {
      expect(postNoteSpy).toHaveBeenCalledTimes(1);
    });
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

  it("shows a pending suggestion with an AI Suggestion label and Accept/Reject buttons", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNoteWithSuggestion);

    renderPage();

    expect(await screen.findByText("AI Suggestion")).toBeInTheDocument();
    expect(await screen.findByText("Consider ordering a Chest X-Ray.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /accept/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /reject/i })).toBeInTheDocument();
  });

  it("accepting a suggestion updates the diagnosis and hides the buttons", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNoteWithSuggestion);
    const resolveSpy = vi.spyOn(api, "resolveSuggestion").mockResolvedValue({
      ...fakeNoteWithSuggestion,
      diagnosis: "Viral URI.\nConsider ordering a Chest X-Ray.",
      suggestions: [{ ...fakeNoteWithSuggestion.suggestions[0], status: "accepted" }],
    });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /accept/i }));

    expect(resolveSpy).toHaveBeenCalledWith("b1", "s1", true);
    expect(await screen.findByText("Accepted")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /accept/i })).not.toBeInTheDocument();
    expect(
      await screen.findByText(/Viral URI\.\s+Consider ordering a Chest X-Ray\./)
    ).toBeInTheDocument();
  });

  it("rejecting a suggestion leaves the diagnosis unchanged and hides the buttons", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNoteWithSuggestion);
    const resolveSpy = vi.spyOn(api, "resolveSuggestion").mockResolvedValue({
      ...fakeNoteWithSuggestion,
      suggestions: [{ ...fakeNoteWithSuggestion.suggestions[0], status: "rejected" }],
    });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /reject/i }));

    expect(resolveSpy).toHaveBeenCalledWith("b1", "s1", false);
    expect(await screen.findByText("Rejected")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /reject/i })).not.toBeInTheDocument();
    expect(screen.getByText("Viral URI.")).toBeInTheDocument();
  });

  it("shows an already-resolved suggestion's state directly, with no buttons", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue({
      ...fakeNoteWithSuggestion,
      suggestions: [{ ...fakeNoteWithSuggestion.suggestions[0], status: "accepted" }],
    });

    renderPage();

    expect(await screen.findByText("Accepted")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /accept/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /reject/i })).not.toBeInTheDocument();
  });

  it("edits and saves the medications, re-rendering with the returned list", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNote);
    const updateSpy = vi.spyOn(api, "updateMedications").mockResolvedValue({
      ...fakeNote,
      medications: ["Ibuprofen 400mg TID"],
    });

    const user = userEvent.setup();
    renderPage();

    const textarea = await screen.findByLabelText(/medications/i);
    expect(textarea).toHaveValue("Paracetamol 500mg PRN");

    await user.clear(textarea);
    await user.type(textarea, "Ibuprofen 400mg TID");
    await user.click(screen.getByRole("button", { name: /save/i }));

    expect(updateSpy).toHaveBeenCalledWith("b1", ["Ibuprofen 400mg TID"]);
    expect(await screen.findByDisplayValue("Ibuprofen 400mg TID")).toBeInTheDocument();
  });

  it("approving the prescription locks it and shows the read-only view", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue(fakeNote);
    const approveSpy = vi.spyOn(api, "approvePrescription").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
    });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /approve/i }));

    expect(approveSpy).toHaveBeenCalledWith("b1");
    expect(await screen.findByText(/Approved/)).toBeInTheDocument();
    expect(screen.queryByLabelText(/medications/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /save/i })).not.toBeInTheDocument();
    expect(screen.getByText("Paracetamol 500mg PRN")).toBeInTheDocument();
  });

  it("shows an already-approved prescription as read-only on first render", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
    });

    renderPage();

    expect(await screen.findByText(/Approved/)).toBeInTheDocument();
    expect(screen.queryByLabelText(/medications/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /approve/i })).not.toBeInTheDocument();
  });

  it("shows a Send Prescription button for an approved note", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
    });

    renderPage();

    expect(
      await screen.findByRole("button", { name: /send prescription/i })
    ).toBeInTheDocument();
  });

  it("sending the prescription shows who it was sent to", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
    });
    const sendSpy = vi.spyOn(api, "sendPrescription").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
      sent_at: "2026-07-02T09:12:00Z",
      sent_to: "jane@example.com",
    });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: /send prescription/i }));

    expect(sendSpy).toHaveBeenCalledWith("b1");
    expect(await screen.findByText(/Sent to jane@example.com/)).toBeInTheDocument();
  });

  it("shows an already-sent prescription's info on first render, with the button still active", async () => {
    vi.spyOn(api, "getBooking").mockResolvedValue(booking);
    vi.spyOn(api, "getTranscript").mockResolvedValue({
      booking_id: "b1",
      text: "Existing transcript text.",
      created_at: "2026-07-02T09:00:00Z",
      updated_at: "2026-07-02T09:00:00Z",
    });
    vi.spyOn(api, "getNote").mockResolvedValue({
      ...fakeNote,
      prescription_status: "approved",
      approved_at: "2026-07-02T09:10:00Z",
      sent_at: "2026-07-02T09:12:00Z",
      sent_to: "jane@example.com",
    });

    renderPage();

    expect(await screen.findByText(/Sent to jane@example.com/)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /send prescription/i })
    ).toBeEnabled();
  });
});
