import { useCallback, useEffect, useState } from "react";
import { ApiError, getMyPrescriptions, type MyPrescriptionsOut } from "../../api/client";

export default function PrescriptionsTab() {
  const [prescriptions, setPrescriptions] = useState<MyPrescriptionsOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setPrescriptions(await getMyPrescriptions());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load your prescriptions.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <>
      <h2>Your Prescriptions</h2>
      <button type="button" onClick={load}>
        Refresh
      </button>

      {error && <p role="alert">{error}</p>}

      {prescriptions && prescriptions.entries.length === 0 && <p>No prescriptions yet.</p>}

      {prescriptions && prescriptions.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Doctor</th>
              <th>Visit date</th>
              <th>Diagnosis</th>
              <th>Medications</th>
              <th>Sent</th>
            </tr>
          </thead>
          <tbody>
            {prescriptions.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.doctor_full_name}</td>
                <td>{new Date(entry.scheduled_at).toLocaleString()}</td>
                <td>{entry.diagnosis || "—"}</td>
                <td>
                  {entry.medications.length > 0 ? (
                    <ul>
                      {entry.medications.map((medication, index) => (
                        <li key={index}>{medication}</li>
                      ))}
                    </ul>
                  ) : (
                    "None suggested"
                  )}
                </td>
                <td>{entry.sent_at ? new Date(entry.sent_at).toLocaleString() : "Not sent"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
