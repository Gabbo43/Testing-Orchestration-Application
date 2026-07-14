import { useEffect, useState } from "react";
import { ApiError, getAppointments, type AppointmentsOut } from "../../api/client";

export default function AppointmentsTab() {
  const [appointments, setAppointments] = useState<AppointmentsOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAppointments()
      .then(setAppointments)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load appointments.")
      );
  }, []);

  return (
    <>
      {error && <p role="alert">{error}</p>}

      {appointments && appointments.entries.length === 0 && <p>No appointments yet.</p>}

      {appointments && appointments.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Reason</th>
              <th>Status</th>
              <th>Booked at</th>
            </tr>
          </thead>
          <tbody>
            {appointments.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.full_name}</td>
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
