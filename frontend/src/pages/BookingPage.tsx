import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ApiError, createBooking, type BookingOut } from "../api/client";

export default function BookingPage() {
  const [fullName, setFullName] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [reasonForVisit, setReasonForVisit] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BookingOut | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const hasContactMethod = contactPhone.trim() !== "" || contactEmail.trim() !== "";

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setResult(null);

    if (!hasContactMethod) {
      setError("Please provide a phone number or an email address.");
      return;
    }

    setSubmitting(true);
    try {
      const booking = await createBooking({
        full_name: fullName,
        date_of_birth: dateOfBirth,
        contact_phone: contactPhone || null,
        contact_email: contactEmail || null,
        reason_for_visit: reasonForVisit,
      });
      setResult(booking);
      setFullName("");
      setDateOfBirth("");
      setContactPhone("");
      setContactEmail("");
      setReasonForVisit("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit booking.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main>
      <h1>Book a Patient</h1>
      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="full_name">Full name</label>
          <input
            id="full_name"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="date_of_birth">Date of birth</label>
          <input
            id="date_of_birth"
            type="date"
            required
            value={dateOfBirth}
            onChange={(e) => setDateOfBirth(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="contact_phone">Phone</label>
          <input
            id="contact_phone"
            value={contactPhone}
            onChange={(e) => setContactPhone(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="contact_email">Email</label>
          <input
            id="contact_email"
            type="email"
            value={contactEmail}
            onChange={(e) => setContactEmail(e.target.value)}
          />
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
          {submitting ? "Booking..." : "Book patient"}
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      {result && (
        <p>
          Booked. Queue position: <strong>{result.queue_position}</strong>.{" "}
          <Link to="/queue">View queue</Link>
        </p>
      )}
    </main>
  );
}
