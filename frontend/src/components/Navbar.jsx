import { Link, NavLink, useLocation } from "react-router-dom";
import Logo from "./Logo";

const links = [
  { to: "/", label: "Market" },
  { to: "/jobs-reality", label: "Jobs Reality" },
  { to: "/careers", label: "Careers" },
];

export default function Navbar() {
  const location = useLocation();

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to={{ pathname: "/", search: location.search }} className="brand">
          <Logo />
          JobScope
        </Link>
        <nav className="nav-links" aria-label="Main">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={{ pathname: l.to, search: location.search }}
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
