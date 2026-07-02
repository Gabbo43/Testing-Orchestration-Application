import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ApiError,
  getBooking,
  getTranscript,
  postTranscript,
  type BookingDetailOut,
  type TranscriptOut,
} from "../api/client";

type RecordingState = "idle" | "recording" | "uploading";

export default function ConsultationDetailPage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const [booking, setBooking] = useState<BookingDetailOut | null>(null);
  const [transcript, setTranscript] = useState<TranscriptOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recordingState, setRecordingState] = useState<RecordingState>("idle");

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const load = useCallback(async () => {
    if (!bookingId) return;
    setError(null);
    try {
      const [bookingResult, transcriptResult] = await Promise.all([
        getBooking(bookingId),
        getTranscript(bookingId),
      ]);
      setBooking(bookingResult);
      setTranscript(transcriptResult);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load the consultation.");
    }
  }, [bookingId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleStartRecording() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        void handleUpload(new Blob(chunksRef.current, { type: recorder.mimeType }));
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setRecordingState("recording");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to access the microphone.");
    }
  }

  function handleStopRecording() {
    mediaRecorderRef.current?.stop();
  }

  async function handleUpload(audio: Blob) {
    if (!bookingId) return;
    setRecordingState("uploading");
    try {
      const result = await postTranscript(bookingId, audio);
      setTranscript(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to transcribe the recording.");
    } finally {
      setRecordingState("idle");
    }
  }

  return (
    <main>
      <p>
        <Link to="/queue">Back to queue</Link>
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
    </main>
  );
}
