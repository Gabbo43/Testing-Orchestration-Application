import { useCallback, useEffect, useState } from "react";
import { ApiError, getMyBookings, type MyBookingsOut } from "../api/client";

export default function PatientDashboardPage() {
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
    <main>
      <h1>My Bookings</h1>
      <button type="button" onClick={load}>
        Refresh
      </button>

      {error && <p role="alert">{error}</p>}

      {bookings && bookings.entries.length === 0 && <p>No bookings yet.</p>}

      {bookings && bookings.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Reason</th>
              <th>Status</th>
              <th>Booked at</th>
              <th>Queue position</th>
            </tr>
          </thead>
          <tbody>
            {bookings.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.reason_for_visit}</td>
                <td>{entry.status}</td>
                <td>{new Date(entry.booked_at).toLocaleString()}</td>
                <td>{entry.queue_position ?? "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
