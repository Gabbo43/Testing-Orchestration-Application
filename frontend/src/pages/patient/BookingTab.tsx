import { useState, type FormEvent } from "react";
import { ApiError, createMyBooking, type BookingOut } from "../../api/client";

export default function BookingTab() {
  const [reasonForVisit, setReasonForVisit] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BookingOut | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setResult(null);
    setSubmitting(true);
    try {
      const booking = await createMyBooking({ reason_for_visit: reasonForVisit });
      setResult(booking);
      setReasonForVisit("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit booking.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <h2>Book a Visit</h2>
      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="reason_for_visit">Reason for visit</label>
          <textarea
            id="reason_for_visit"
            required
            value={reasonForVisit}
            onChange={(e) => setReasonForVisit(e.target.value)}
          />
        </div>
        <button type="submit" disabled={submitting}>
          {submitting ? "Booking..." : "Book"}
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      {result && (
        <p>
          Booked. Queue position: <strong>{result.queue_position}</strong>. Check the Dashboard tab
          to see it.
        </p>
      )}
    </>
  );
}
