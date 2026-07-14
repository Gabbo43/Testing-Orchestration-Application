import { BrowserRouter, Routes, Route } from "react-router-dom";
import BookingPage from "./pages/BookingPage";
import DoctorDashboardPage from "./pages/DoctorDashboardPage";
import LoginPage from "./pages/LoginPage";
import CreateAccountPage from "./pages/CreateAccountPage";
import PatientRegisterPage from "./pages/PatientRegisterPage";
import PatientDashboardPage from "./pages/PatientDashboardPage";
import ConsultationDetailPage from "./pages/ConsultationDetailPage";
import RequireRole from "./components/RequireRole";
import SiteHeader from "./components/SiteHeader";

function App() {
  return (
    <BrowserRouter>
      <SiteHeader />
      <Routes>
        <Route
          path="/"
          element={
            <RequireRole role="admin">
              <BookingPage />
            </RequireRole>
          }
        />
        <Route
          path="/queue"
          element={
            <RequireRole role="doctor">
              <DoctorDashboardPage />
            </RequireRole>
          }
        />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<PatientRegisterPage />} />
        <Route
          path="/admin/accounts"
          element={
            <RequireRole role="admin">
              <CreateAccountPage />
            </RequireRole>
          }
        />
        <Route
          path="/patient"
          element={
            <RequireRole role="patient">
              <PatientDashboardPage />
            </RequireRole>
          }
        />
        <Route
          path="/consultation/:bookingId"
          element={
            <RequireRole role="doctor">
              <ConsultationDetailPage />
            </RequireRole>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
