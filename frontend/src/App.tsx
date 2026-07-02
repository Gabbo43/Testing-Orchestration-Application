import { BrowserRouter, Routes, Route } from "react-router-dom";
import BookingPage from "./pages/BookingPage";
import QueuePage from "./pages/QueuePage";
import LoginPage from "./pages/LoginPage";
import CreateAccountPage from "./pages/CreateAccountPage";
import RequireRole from "./components/RequireRole";

function App() {
  return (
    <BrowserRouter>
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
              <QueuePage />
            </RequireRole>
          }
        />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/admin/accounts"
          element={
            <RequireRole role="admin">
              <CreateAccountPage />
            </RequireRole>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
