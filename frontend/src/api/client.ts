const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface BookingCreate {
  full_name: string;
  date_of_birth: string;
  contact_phone?: string | null;
  contact_email?: string | null;
  doctor_id: string;
  scheduled_at: string;
  reason_for_visit: string;
}

export interface BookingOut {
  booking_id: string;
  patient_id: string;
  full_name: string;
  doctor_id: string;
  doctor_full_name: string;
  scheduled_at: string;
  reason_for_visit: string;
  status: string;
  booked_at: string;
}

export interface DoctorOut {
  doctor_id: string;
  full_name: string;
}

export interface DoctorsOut {
  count: number;
  entries: DoctorOut[];
}

export interface AvailableSlotsOut {
  slots: string[];
}

export interface ConsultationOut {
  booking_id: string;
  patient_id: string;
  full_name: string;
  reason_for_visit: string;
  status: string;
  scheduled_at: string;
  called_at: string;
}

export interface ConsultationsOut {
  count: number;
  entries: ConsultationOut[];
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginOut {
  email: string;
  role: string;
}

export interface MeOut {
  email: string;
  role: string;
}

export interface UserCreate {
  email: string;
  password: string;
  role: "admin" | "doctor";
  full_name?: string | null;
}

export interface UserOut {
  id: string;
  email: string;
  role: string;
  full_name: string | null;
}

export interface PatientRegisterRequest {
  email: string;
  password: string;
  full_name: string;
  date_of_birth: string;
  contact_phone?: string | null;
}

export interface PatientProfileOut {
  patient_id: string;
  full_name: string;
  date_of_birth: string;
  contact_phone: string | null;
  contact_email: string | null;
}

export interface SelfBookingCreate {
  doctor_id: string;
  scheduled_at: string;
  reason_for_visit: string;
}

export interface MyBookingOut {
  booking_id: string;
  doctor_full_name: string;
  scheduled_at: string;
  reason_for_visit: string;
  status: string;
  booked_at: string;
}

export interface MyBookingsOut {
  count: number;
  entries: MyBookingOut[];
}

export interface BookingDetailOut {
  booking_id: string;
  patient_id: string;
  full_name: string;
  doctor_id: string;
  doctor_full_name: string;
  scheduled_at: string;
  reason_for_visit: string;
  status: string;
  booked_at: string;
}

export interface AppointmentsOut {
  count: number;
  entries: BookingDetailOut[];
}

export interface PatientOut {
  patient_id: string;
  full_name: string;
  date_of_birth: string;
  contact_phone: string | null;
  contact_email: string | null;
}

export interface PatientsOut {
  count: number;
  entries: PatientOut[];
}

export interface PrescriptionSummaryOut {
  booking_id: string;
  full_name: string;
  prescription_status: "draft" | "approved";
  medications: string[];
  sent_at: string | null;
}

export interface PrescriptionsOut {
  count: number;
  entries: PrescriptionSummaryOut[];
}

export interface MyPrescriptionOut {
  booking_id: string;
  doctor_full_name: string;
  scheduled_at: string;
  diagnosis: string;
  medications: string[];
  approved_at: string | null;
  sent_at: string | null;
}

export interface MyPrescriptionsOut {
  count: number;
  entries: MyPrescriptionOut[];
}

export interface TranscriptOut {
  booking_id: string;
  text: string;
  created_at: string;
  updated_at: string;
}

export interface Suggestion {
  id: string;
  text: string;
  status: "pending" | "accepted" | "rejected";
}

export interface NoteOut {
  booking_id: string;
  history: string;
  examination: string;
  diagnosis: string;
  medications: string[];
  suggestions: Suggestion[];
  prescription_status: "draft" | "approved";
  approved_at: string | null;
  sent_at: string | null;
  sent_to: string | null;
  generation_ms: number;
  created_at: string;
  updated_at: string;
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
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getDoctors(): Promise<DoctorsOut> {
  const response = await fetch(`${API_BASE_URL}/api/doctors`, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getDoctorAvailability(
  doctorId: string,
  date: string
): Promise<AvailableSlotsOut> {
  const response = await fetch(
    `${API_BASE_URL}/api/doctors/${doctorId}/availability?date=${date}`,
    { credentials: "include" }
  );
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getAppointmentsForDay(date: string): Promise<AppointmentsOut> {
  const response = await fetch(`${API_BASE_URL}/api/appointments?date=${date}`, {
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function startConsultation(bookingId: string): Promise<ConsultationOut> {
  const response = await fetch(`${API_BASE_URL}/api/appointments/${bookingId}/start`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getConsultations(): Promise<ConsultationsOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations`, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function login(payload: LoginRequest): Promise<LoginOut> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function logout(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/auth/logout`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
}

export async function getCurrentUser(): Promise<MeOut> {
  const response = await fetch(`${API_BASE_URL}/api/auth/me`, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function createUser(payload: UserCreate): Promise<UserOut> {
  const response = await fetch(`${API_BASE_URL}/api/auth/users`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function registerPatient(payload: PatientRegisterRequest): Promise<LoginOut> {
  const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getMyBookings(): Promise<MyBookingsOut> {
  const response = await fetch(`${API_BASE_URL}/api/patients/me/bookings`, {
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function createMyBooking(payload: SelfBookingCreate): Promise<BookingOut> {
  const response = await fetch(`${API_BASE_URL}/api/patients/me/bookings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getMyProfile(): Promise<PatientProfileOut | null> {
  const response = await fetch(`${API_BASE_URL}/api/patients/me`, { credentials: "include" });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getBooking(bookingId: string): Promise<BookingDetailOut> {
  const response = await fetch(`${API_BASE_URL}/api/bookings/${bookingId}`, {
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getAppointments(): Promise<AppointmentsOut> {
  const response = await fetch(`${API_BASE_URL}/api/bookings`, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getPatients(): Promise<PatientsOut> {
  const response = await fetch(`${API_BASE_URL}/api/patients`, { credentials: "include" });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getPrescriptions(): Promise<PrescriptionsOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/prescriptions`, {
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getMyPrescriptions(): Promise<MyPrescriptionsOut> {
  const response = await fetch(`${API_BASE_URL}/api/patients/me/prescriptions`, {
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getTranscript(bookingId: string): Promise<TranscriptOut | null> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/${bookingId}/transcript`, {
    credentials: "include",
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function postTranscript(
  bookingId: string,
  audio: Blob,
  append = false
): Promise<TranscriptOut> {
  const formData = new FormData();
  formData.append("file", audio, "recording.webm");
  const url = `${API_BASE_URL}/api/consultations/${bookingId}/transcript${append ? "?append=true" : ""}`;
  const response = await fetch(url, {
    method: "POST",
    body: formData,
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function getNote(bookingId: string): Promise<NoteOut | null> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/${bookingId}/note`, {
    credentials: "include",
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function postNote(bookingId: string): Promise<NoteOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/${bookingId}/note`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function resolveSuggestion(
  bookingId: string,
  suggestionId: string,
  accept: boolean
): Promise<NoteOut> {
  const response = await fetch(
    `${API_BASE_URL}/api/consultations/${bookingId}/note/suggestions/${suggestionId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ accept }),
      credentials: "include",
    }
  );
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function updateMedications(
  bookingId: string,
  medications: string[]
): Promise<NoteOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/${bookingId}/note/medications`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ medications }),
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function approvePrescription(bookingId: string): Promise<NoteOut> {
  const response = await fetch(`${API_BASE_URL}/api/consultations/${bookingId}/note/approve`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}

export async function sendPrescription(bookingId: string): Promise<NoteOut> {
  const response = await fetch(
    `${API_BASE_URL}/api/consultations/${bookingId}/note/send-prescription`,
    {
      method: "POST",
      credentials: "include",
    }
  );
  if (!response.ok) {
    throw new ApiError(await parseErrorDetail(response));
  }
  return response.json();
}
