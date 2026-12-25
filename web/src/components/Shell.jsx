import { NavLink, Outlet } from "react-router-dom";
import InstallPrompt from "./InstallPrompt";
import { IconFamily, IconMe, IconToday } from "./Icons";

export default function Shell() {
  return (
    <>
      <div className="app-shell">
        <header className="topbar">
          <a className="brand" href="/">
            <img src="/mark.svg" alt="" />
            Ghar Ki Gita
          </a>
          <a className="top-link" href="/chapters">Verses</a>
        </header>
        <InstallPrompt />
        <Outlet />
      </div>
      <nav className="dock" aria-label="Main">
        <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
          <IconToday />
          Today
        </NavLink>
        <NavLink to="/family" className={({ isActive }) => (isActive ? "active" : "")}>
          <IconFamily />
          Family
        </NavLink>
        <NavLink to="/me" className={({ isActive }) => (isActive ? "active" : "")}>
          <IconMe />
          Me
        </NavLink>
      </nav>
    </>
  );
}
