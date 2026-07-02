import { BrowserRouter, Routes, Route } from "react-router-dom";
import BookingPage from "./pages/BookingPage";
import QueuePage from "./pages/QueuePage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<BookingPage />} />
        <Route path="/queue" element={<QueuePage />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
