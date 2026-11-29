import { Link, NavLink } from "react-router-dom";
import Logo from "./Logo";

const links = [
  { to: "/", label: "Market" },
  { to: "/jobs-reality", label: "Jobs Reality" },
  { to: "/careers", label: "Careers" },
  { to: "/roadmap", label: "Roadmap" },
];

export default function Navbar() {
  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand">
          <Logo />
          JobScope AI
        </Link>
        <nav className="nav-links" aria-label="Main">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.to === "/"}
              className={({ isActive }) => "nav-link" + (isActive ? " active" : "")}
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}
