import { useNavigate } from "react-router-dom";
import logo from "../assets/logo.svg";
import { logout } from "../api/client";

export default function SiteHeader() {
  const navigate = useNavigate();

  async function handleLogout() {
    try {
      await logout();
    } catch {
      // Navigate to /login regardless - the goal is to always land the
      // user back at the login screen, not to surface a logout error.
    }
    navigate("/login");
  }

  return (
    <header>
      <img className="site-logo" src={logo} alt="OPD-Vertex" />
      <button type="button" className="logout-button" onClick={handleLogout}>
        Log out
      </button>
    </header>
  );
}
