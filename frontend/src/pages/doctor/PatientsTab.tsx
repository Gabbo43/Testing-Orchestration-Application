import { useEffect, useState } from "react";
import { ApiError, getPatients, type PatientsOut } from "../../api/client";

export default function PatientsTab() {
  const [patients, setPatients] = useState<PatientsOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPatients()
      .then(setPatients)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load patients."));
  }, []);

  return (
    <>
      {error && <p role="alert">{error}</p>}

      {patients && patients.entries.length === 0 && <p>No patients yet.</p>}

      {patients && patients.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Date of birth</th>
              <th>Phone</th>
              <th>Email</th>
            </tr>
          </thead>
          <tbody>
            {patients.entries.map((entry) => (
              <tr key={entry.patient_id}>
                <td>{entry.full_name}</td>
                <td>{entry.date_of_birth}</td>
                <td>{entry.contact_phone ?? "-"}</td>
                <td>{entry.contact_email ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
