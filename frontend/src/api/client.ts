const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface BookingCreate {
  full_name: string;
  date_of_birth: string;
  contact_phone?: string | null;
  contact_email?: string | null;
  reason_for_visit: string;
}

export interface BookingOut {
  booking_id: string;
  patient_id: string;
  full_name: string;
  reason_for_visit: string;
  status: string;
  booked_at: string;
  queue_position: number;
}

export interface QueueOut {
  count: number;
  entries: BookingOut[];
}

export interface ConsultationOut {
  booking_id: string;
  patient_id: string;
  full_name: string;
  reason_for_visit: string;
  status: string;
  called_at: string;
}

export interface ConsultationsOut {
  count: number;
  entries: ConsultationOut[];
}

export class ApiError extends Error {
  detail?: unknown;

  constructor(message: string, detail?: unknown) {
    super(message);
    this.detail = detail;
  }
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (Array.isArray(body.detail)) {
      return body.detail.map((item: { msg?: string }) => item.msg).join("; ");
    }
    return body.detail ?? response.statusText;
  } catch {
    return response.statusText;
  }
}

export async function createBooking(payload: BookingCreate): Promise<BookingOut> {
  const response = await fetch(`${API_BASE_URL}/api/bookings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getQueue(): Promise<QueueOut> {
  const response = await fetch(`${API_BASE_URL}/api/queue`);
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function callNextPatient(): Promise<ConsultationOut> {
  const response = await fetch(`${API_BASE_URL}/api/queue/call-next`, { method: "POST" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getConsultations(): Promise<ConsultationsOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations`);
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}
