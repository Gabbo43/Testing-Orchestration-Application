import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ApiError,
  callNextPatient,
  getConsultations,
  getQueue,
  type ConsultationsOut,
  type QueueOut,
} from "../api/client";

const POLL_INTERVAL_MS = 5000;

export default function QueuePage() {
  const [queue, setQueue] = useState<QueueOut | null>(null);
  const [consultations, setConsultations] = useState<ConsultationsOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [calling, setCalling] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [queueResult, consultationsResult] = await Promise.all([
        getQueue(),
        getConsultations(),
      ]);
      setQueue(queueResult);
      setConsultations(consultationsResult);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load the queue.");
    }
  }, []);

  useEffect(() => {
    load();
    const interval = setInterval(load, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [load]);

  async function handleCallNext() {
    setCalling(true);
    try {
      await callNextPatient();
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to call the next patient.");
    } finally {
      setCalling(false);
    }
  }

  return (
    <main>
      <h1>Consultation Queue</h1>
      <p>
        <Link to="/">Book another patient</Link>
      </p>
      <button type="button" onClick={load}>
        Refresh
      </button>

      {error && <p role="alert">{error}</p>}

      <h2>Waiting</h2>
      {queue && queue.entries.length === 0 && <p>No patients waiting.</p>}

      {queue && queue.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Position</th>
              <th>Name</th>
              <th>Reason</th>
              <th>Booked at</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {queue.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.queue_position}</td>
                <td>{entry.full_name}</td>
                <td>{entry.reason_for_visit}</td>
                <td>{new Date(entry.booked_at).toLocaleString()}</td>
                <td>
                  {entry.queue_position === 1 && (
                    <button type="button" onClick={handleCallNext} disabled={calling}>
                      Call into consultation
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h2>Currently in Consultation</h2>
      {consultations && consultations.entries.length === 0 && (
        <p>No patients in consultation.</p>
      )}

      {consultations && consultations.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Reason</th>
              <th>Called at</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {consultations.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.full_name}</td>
                <td>{entry.reason_for_visit}</td>
                <td>{new Date(entry.called_at).toLocaleString()}</td>
                <td>
                  <Link to={`/consultation/${entry.booking_id}`}>Open</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
