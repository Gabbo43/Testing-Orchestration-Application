import { BrowserRouter, Routes, Route } from "react-router-dom";
import BookingPage from "./pages/BookingPage";
import QueuePage from "./pages/QueuePage";
import LoginPage from "./pages/LoginPage";
import CreateAccountPage from "./pages/CreateAccountPage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<BookingPage />} />
        <Route path="/queue" element={<QueuePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/admin/accounts" element={<CreateAccountPage />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
