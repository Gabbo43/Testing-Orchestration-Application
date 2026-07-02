import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, getQueue, type QueueOut } from "../api/client";

export default function QueuePage() {
  const [queue, setQueue] = useState<QueueOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setQueue(await getQueue());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load the queue.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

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

      {queue && queue.entries.length === 0 && <p>No patients waiting.</p>}

      {queue && queue.entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Position</th>
              <th>Name</th>
              <th>Reason</th>
              <th>Booked at</th>
            </tr>
          </thead>
          <tbody>
            {queue.entries.map((entry) => (
              <tr key={entry.booking_id}>
                <td>{entry.queue_position}</td>
                <td>{entry.full_name}</td>
                <td>{entry.reason_for_visit}</td>
                <td>{new Date(entry.booked_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
