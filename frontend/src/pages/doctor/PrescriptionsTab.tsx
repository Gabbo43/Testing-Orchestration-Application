import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, getPrescriptions, type PrescriptionsOut } from "../../api/client";

export default function PrescriptionsTab() {
  const [prescriptions, setPrescriptions] = useState<PrescriptionsOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPrescriptions()
      .then(setPrescriptions)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load prescriptions.")
      );
  }, []);

  return (
    <>
      {error && <p role="alert">{error}</p>}

      {prescriptions && prescriptions.entries.length === 0 && <p>No prescriptions yet.</p>}

      {prescriptions && prescriptions.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Patient</th>
              <th>Status</th>
              <th>Medications</th>
              <th>Sent at</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {prescriptions.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.full_name}</td>
                <td>{entry.prescription_status}</td>
                <td>{entry.medications.join(", ")}</td>
                <td>{entry.sent_at ? new Date(entry.sent_at).toLocaleString() : "Not sent"}</td>
                <td>
                  <Link to={`/consultation/${entry.booking_id}`}>Open</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
