import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ApiError,
  getAppointmentsForDay,
  getConsultations,
  startConsultation,
  type BookingDetailOut,
  type ConsultationsOut,
} from "../../api/client";

// Mirrors the fixed clinic hours in backend/opdvertex/modules/scheduling/service.py
// (CLINIC_OPEN/CLINIC_CLOSE/SLOT_MINUTES) - not independently configurable here.
const CLINIC_OPEN_HOUR = 9;
const CLINIC_CLOSE_HOUR = 17;
const SLOT_MINUTES = 30;

const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function generateSlotLabels(): string[] {
  const labels: string[] = [];
  for (
    let minutes = CLINIC_OPEN_HOUR * 60;
    minutes < CLINIC_CLOSE_HOUR * 60;
    minutes += SLOT_MINUTES
  ) {
    const hh = String(Math.floor(minutes / 60)).padStart(2, "0");
    const mm = String(minutes % 60).padStart(2, "0");
    labels.push(`${hh}:${mm}`);
  }
  return labels;
}

const SLOT_LABELS = generateSlotLabels();

function toDateKey(date: Date): string {
  // Local calendar-date components, not toISOString() - that converts to
  // UTC first, which shifts the date across midnight for any non-zero
  // timezone offset and made appointments show up under the wrong day.
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function startOfWeek(date: Date): Date {
  const d = new Date(date);
  const day = d.getDay();
  const diff = day === 0 ? -6 : 1 - day;
  d.setDate(d.getDate() + diff);
  d.setHours(0, 0, 0, 0);
  return d;
}

function addDays(date: Date, days: number): Date {
  const d = new Date(date);
  d.setDate(d.getDate() + days);
  return d;
}

export default function HomeTab() {
  const [weekStart, setWeekStart] = useState(() => startOfWeek(new Date()));
  const weekDays = useMemo(
    () => Array.from({ length: 7 }, (_, i) => addDays(weekStart, i)),
    [weekStart]
  );

  const [appointmentsByDay, setAppointmentsByDay] = useState<Record<string, BookingDetailOut[]>>(
    {}
  );
  const [consultations, setConsultations] = useState<ConsultationsOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [startingId, setStartingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const results = await Promise.all(
        weekDays.map((day) => getAppointmentsForDay(toDateKey(day)))
      );
      const byDay: Record<string, BookingDetailOut[]> = {};
      weekDays.forEach((day, i) => {
        byDay[toDateKey(day)] = results[i].entries;
      });
      setAppointmentsByDay(byDay);
      setConsultations(await getConsultations());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load the calendar.");
    }
  }, [weekDays]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleStart(bookingId: string) {
    setStartingId(bookingId);
    try {
      await startConsultation(bookingId);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start the consultation.");
    } finally {
      setStartingId(null);
    }
  }

  return (
    <>
      <div className="calendar-nav">
        <button type="button" onClick={() => setWeekStart((prev) => addDays(prev, -7))}>
          Previous week
        </button>
        <button type="button" onClick={() => setWeekStart(startOfWeek(new Date()))}>
          This week
        </button>
        <button type="button" onClick={() => setWeekStart((prev) => addDays(prev, 7))}>
          Next week
        </button>
        <button type="button" onClick={load}>
          Refresh
        </button>
      </div>

      {error && <p role="alert">{error}</p>}

      <div className="calendar-scroll">
        <div className="calendar-grid">
          <div className="calendar-cell calendar-corner" />
          {weekDays.map((day, i) => (
            <div className="calendar-cell calendar-day-header" key={toDateKey(day)}>
              <div>{DAY_LABELS[i]}</div>
              <div>{day.toLocaleDateString(undefined, { month: "short", day: "numeric" })}</div>
            </div>
          ))}

          {SLOT_LABELS.map((slot) => (
            <Fragment key={slot}>
              <div className="calendar-cell calendar-time-label">{slot}</div>
              {weekDays.map((day) => {
                const dateKey = toDateKey(day);
                const entry = (appointmentsByDay[dateKey] ?? []).find(
                  (candidate) => candidate.scheduled_at.slice(11, 16) === slot
                );
                return (
                  <div className="calendar-cell calendar-slot" key={`${dateKey}-${slot}`}>
                    {entry && (
                      <div className={`calendar-appointment calendar-status-${entry.status}`}>
                        <strong>{entry.full_name}</strong>
                        <span>{entry.reason_for_visit}</span>
                        {entry.status === "scheduled" && (
                          <button
                            type="button"
                            onClick={() => handleStart(entry.booking_id)}
                            disabled={startingId === entry.booking_id}
                          >
                            Start
                          </button>
                        )}
                        {entry.status === "in_consultation" && (
                          <Link to={`/consultation/${entry.booking_id}`}>Open</Link>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </Fragment>
          ))}
        </div>
      </div>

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
    </>
  );
}
