import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ApiError,
  approvePrescription,
  getBooking,
  getNote,
  getTranscript,
  postNote,
  postTranscript,
  resolveSuggestion,
  sendPrescription,
  updateMedications,
  type BookingDetailOut,
  type NoteOut,
  type TranscriptOut,
} from "../api/client";

type RecordingState = "idle" | "recording" | "uploading";
type NoteState = "idle" | "generating";

// Rolling near-live transcription: instead of one long recording uploaded
// once at the end, the mic stays open the whole time but re-records in
// back-to-back short segments, each transcribed independently through the
// existing single-shot pipeline as soon as it completes. A single long
// MediaRecorder with the `timeslice` option can't be used for this - only
// its first emitted chunk contains the container header, so later slices
// aren't independently valid/decodable audio files on their own.
const SEGMENT_DURATION_MS = 8000;

export default function ConsultationDetailPage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const [booking, setBooking] = useState<BookingDetailOut | null>(null);
  const [transcript, setTranscript] = useState<TranscriptOut | null>(null);
  const [note, setNote] = useState<NoteOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recordingState, setRecordingState] = useState<RecordingState>("idle");
  const [noteState, setNoteState] = useState<NoteState>("idle");
  const [resolvingId, setResolvingId] = useState<string | null>(null);
  const [medicationsDraft, setMedicationsDraft] = useState("");
  const [savingMedications, setSavingMedications] = useState(false);
  const [approving, setApproving] = useState(false);
  const [sending, setSending] = useState(false);

  const streamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const segmentTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const stopRequestedRef = useRef(false);
  const isFirstSegmentRef = useRef(true);

  // Keyed on the medications *content*, not the `note` object identity, so
  // an unrelated update (e.g. accepting a suggestion, which only touches
  // diagnosis) doesn't clobber medication edits the doctor has in progress.
  const medicationsKey = note?.medications.join("\n") ?? "";
  useEffect(() => {
    setMedicationsDraft(medicationsKey);
  }, [medicationsKey]);

  const generateNote = useCallback(async () => {
    if (!bookingId) return;
    setNoteState("generating");
    try {
      const result = await postNote(bookingId);
      setNote(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate the note.");
    } finally {
      setNoteState("idle");
    }
  }, [bookingId]);

  const load = useCallback(async () => {
    if (!bookingId) return;
    setError(null);
    try {
      const [bookingResult, transcriptResult, noteResult] = await Promise.all([
        getBooking(bookingId),
        getTranscript(bookingId),
        getNote(bookingId),
      ]);
      setBooking(bookingResult);
      setTranscript(transcriptResult);
      setNote(noteResult);
      // Self-heal: if a transcript exists but no note was ever generated
      // (e.g. the tab closed before the auto-triggered request went out),
      // fire it now instead of leaving the doctor with no way to get one.
      if (transcriptResult && !noteResult) {
        void generateNote();
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load the consultation.");
    }
  }, [bookingId, generateNote]);

  useEffect(() => {
    load();
  }, [load]);

  function startSegment() {
    const stream = streamRef.current;
    if (!stream) return;
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunks.push(event.data);
    };
    recorder.onstop = () => {
      void handleSegmentUpload(new Blob(chunks, { type: recorder.mimeType }));
    };
    mediaRecorderRef.current = recorder;
    recorder.start();
    segmentTimeoutRef.current = setTimeout(() => recorder.stop(), SEGMENT_DURATION_MS);
  }

  async function handleStartRecording() {
    setError(null);
    try {
      streamRef.current = await navigator.mediaDevices.getUserMedia({ audio: true });
      stopRequestedRef.current = false;
      isFirstSegmentRef.current = true;
      setRecordingState("recording");
      startSegment();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to access the microphone.");
    }
  }

  function handleStopRecording() {
    stopRequestedRef.current = true;
    if (segmentTimeoutRef.current) {
      clearTimeout(segmentTimeoutRef.current);
      segmentTimeoutRef.current = null;
    }
    setRecordingState("uploading");
    mediaRecorderRef.current?.stop();
  }

  async function handleSegmentUpload(audio: Blob) {
    if (!bookingId) return;
    try {
      const result = await postTranscript(bookingId, audio, !isFirstSegmentRef.current);
      setTranscript(result);
      isFirstSegmentRef.current = false;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to transcribe the recording.");
    }

    if (stopRequestedRef.current) {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      setRecordingState("idle");
      void generateNote();
    } else {
      startSegment();
    }
  }

  async function handleResolve(suggestionId: string, accept: boolean) {
    if (!bookingId) return;
    setResolvingId(suggestionId);
    try {
      const result = await resolveSuggestion(bookingId, suggestionId, accept);
      setNote(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update the suggestion.");
    } finally {
      setResolvingId(null);
    }
  }

  async function handleSaveMedications() {
    if (!bookingId) return;
    const medications = medicationsDraft
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line.length > 0);
    setSavingMedications(true);
    try {
      const result = await updateMedications(bookingId, medications);
      setNote(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save the prescription.");
    } finally {
      setSavingMedications(false);
    }
  }

  async function handleApprove() {
    if (!bookingId) return;
    setApproving(true);
    try {
      const result = await approvePrescription(bookingId);
      setNote(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to approve the prescription.");
    } finally {
      setApproving(false);
    }
  }

  async function handleSendPrescription() {
    if (!bookingId) return;
    setSending(true);
    try {
      const result = await sendPrescription(bookingId);
      setNote(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to send the prescription.");
    } finally {
      setSending(false);
    }
  }

  return (
    <main>
      <p>
        <Link to="/queue">Back to calendar</Link>
      </p>
      <h1>Consultation</h1>

      {error && <p role="alert">{error}</p>}

      {booking && (
        <div>
          <p>
            <strong>{booking.full_name}</strong> — {booking.reason_for_visit}
          </p>
          <p>Status: {booking.status}</p>
        </div>
      )}

      <div>
        {recordingState === "idle" && (
          <button type="button" onClick={handleStartRecording}>
            Start Recording
          </button>
        )}
        {recordingState === "recording" && (
          <>
            <p>Recording...</p>
            <button type="button" onClick={handleStopRecording}>
              Stop Recording
            </button>
          </>
        )}
        {recordingState === "uploading" && <p>Transcribing...</p>}
      </div>

      <h2>Transcript</h2>
      {transcript ? <p>{transcript.text}</p> : <p>No transcript yet.</p>}

      <h2>Clinical Alerts</h2>
      {note && note.suggestions.length === 0 && <p>No suggestions.</p>}
      {note && note.suggestions.length > 0 && (
        <ul>
          {note.suggestions.map((suggestion) => (
            <li key={suggestion.id}>
              <span>AI Suggestion</span>
              <p>{suggestion.text}</p>
              {suggestion.status === "pending" ? (
                <>
                  <button
                    type="button"
                    disabled={resolvingId === suggestion.id}
                    onClick={() => handleResolve(suggestion.id, true)}
                  >
                    Accept
                  </button>
                  <button
                    type="button"
                    disabled={resolvingId === suggestion.id}
                    onClick={() => handleResolve(suggestion.id, false)}
                  >
                    Reject
                  </button>
                </>
              ) : (
                <p>{suggestion.status === "accepted" ? "Accepted" : "Rejected"}</p>
              )}
            </li>
          ))}
        </ul>
      )}

      <h2>Clinical Note</h2>
      {noteState === "generating" && <p>Generating note...</p>}
      {noteState === "idle" && !note && <p>No note yet.</p>}
      {note && (
        <div>
          <p>
            <em>AI-generated draft — review before use.</em>
          </p>
          <h3>History</h3>
          <p>{note.history || "—"}</p>
          <h3>Examination</h3>
          <p>{note.examination || "—"}</p>
          <h3>Diagnosis</h3>
          <p>{note.diagnosis || "—"}</p>
          <h3>Draft Prescription</h3>
          {note.prescription_status === "approved" ? (
            <div>
              {note.medications.length > 0 ? (
                <ul>
                  {note.medications.map((medication, index) => (
                    <li key={index}>{medication}</li>
                  ))}
                </ul>
              ) : (
                <p>No medications suggested.</p>
              )}
              <p>Approved{note.approved_at ? ` at ${new Date(note.approved_at).toLocaleString()}` : ""}</p>
              <button type="button" onClick={handleSendPrescription} disabled={sending}>
                Send Prescription
              </button>
              {note.sent_at && (
                <p>
                  Sent to {note.sent_to} at {new Date(note.sent_at).toLocaleString()}
                </p>
              )}
            </div>
          ) : (
            <div>
              <label htmlFor="medications-draft">Medications (one per line)</label>
              <textarea
                id="medications-draft"
                value={medicationsDraft}
                onChange={(event) => setMedicationsDraft(event.target.value)}
              />
              <button type="button" onClick={handleSaveMedications} disabled={savingMedications}>
                Save
              </button>
              <button type="button" onClick={handleApprove} disabled={approving}>
                Approve
              </button>
            </div>
          )}
        </div>
      )}
    </main>
  );
}
