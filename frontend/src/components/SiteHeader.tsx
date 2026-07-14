import logo from "../assets/logo.svg";

export default function SiteHeader() {
  return (
    <header>
      <img className="site-logo" src={logo} alt="OPD-Vertex" />
    </header>
  );
}
