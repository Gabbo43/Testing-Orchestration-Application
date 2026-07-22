import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  createMyBooking,
  getDoctorAvailability,
  getDoctors,
  type BookingOut,
  type DoctorOut,
} from "../../api/client";

function toLocalDateString(date: Date): string {
  // Local calendar-date components, not toISOString() - that converts to
  // UTC first, which shifts the date across midnight for any non-zero
  // timezone offset.
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

const todayIso = toLocalDateString(new Date());

export default function BookingTab() {
  const [reasonForVisit, setReasonForVisit] = useState("");

  const [doctors, setDoctors] = useState<DoctorOut[]>([]);
  const [doctorId, setDoctorId] = useState("");
  const [visitDate, setVisitDate] = useState("");
  const [slots, setSlots] = useState<string[]>([]);
  const [scheduledAt, setScheduledAt] = useState("");
  const [loadingSlots, setLoadingSlots] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BookingOut | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    getDoctors()
      .then((doctorsOut) => setDoctors(doctorsOut.entries))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load doctors."));
  }, []);

  const loadSlots = useCallback(async () => {
    if (!doctorId || !visitDate) {
      setSlots([]);
      setScheduledAt("");
      return;
    }
    setLoadingSlots(true);
    try {
      const availability = await getDoctorAvailability(doctorId, visitDate);
      setSlots(availability.slots);
      setScheduledAt("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load available slots.");
    } finally {
      setLoadingSlots(false);
    }
  }, [doctorId, visitDate]);

  useEffect(() => {
    loadSlots();
  }, [loadSlots]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setResult(null);

    if (!doctorId || !scheduledAt) {
      setError("Please choose a doctor and an available time slot.");
      return;
    }

    setSubmitting(true);
    try {
      const booking = await createMyBooking({
        doctor_id: doctorId,
        scheduled_at: scheduledAt,
        reason_for_visit: reasonForVisit,
      });
      setResult(booking);
      setReasonForVisit("");
      setScheduledAt("");
      await loadSlots();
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
          <label htmlFor="doctor_id">Doctor</label>
          <select
            id="doctor_id"
            required
            value={doctorId}
            onChange={(e) => setDoctorId(e.target.value)}
          >
            <option value="">Select a doctor</option>
            {doctors.map((doctor) => (
              <option key={doctor.doctor_id} value={doctor.doctor_id}>
                {doctor.full_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="visit_date">Date</label>
          <input
            id="visit_date"
            type="date"
            required
            min={todayIso}
            value={visitDate}
            onChange={(e) => setVisitDate(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="scheduled_at">Time</label>
          <select
            id="scheduled_at"
            required
            disabled={!doctorId || !visitDate || loadingSlots}
            value={scheduledAt}
            onChange={(e) => setScheduledAt(e.target.value)}
          >
            <option value="">
              {loadingSlots
                ? "Loading available times..."
                : slots.length === 0
                  ? "No available times"
                  : "Select a time"}
            </option>
            {slots.map((slot) => (
              <option key={slot} value={slot}>
                {new Date(slot).toLocaleTimeString(undefined, {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </option>
            ))}
          </select>
        </div>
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
          Booked with <strong>{result.doctor_full_name}</strong> on{" "}
          {new Date(result.scheduled_at).toLocaleString()}. Check the Dashboard tab to see it.
        </p>
      )}
    </>
  );
}
