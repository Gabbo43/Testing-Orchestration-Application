import { useCallback, useEffect, useState } from "react";
import { ApiError, getMyBookings, type MyBookingsOut } from "../../api/client";

export default function DashboardTab() {
  const [bookings, setBookings] = useState<MyBookingsOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setBookings(await getMyBookings());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load your bookings.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <>
      <h2>Your Bookings</h2>
      <button type="button" onClick={load}>
        Refresh
      </button>

      {error && <p role="alert">{error}</p>}

      {bookings && bookings.entries.length === 0 && <p>No bookings yet.</p>}

      {bookings && bookings.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Doctor</th>
              <th>Scheduled for</th>
              <th>Reason</th>
              <th>Status</th>
              <th>Booked at</th>
            </tr>
          </thead>
          <tbody>
            {bookings.entries.map((entry) => (
              <tr key={entry.booking_id} data-booking-id={entry.booking_id}>
                <td>{entry.doctor_full_name}</td>
                <td>{new Date(entry.scheduled_at).toLocaleString()}</td>
                <td>{entry.reason_for_visit}</td>
                <td>{entry.status}</td>
                <td>{new Date(entry.booked_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
