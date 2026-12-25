import { useEffect } from "react";
import { NavLink, Outlet } from "react-router-dom";
import InstallPrompt from "./InstallPrompt";
import { applyPrefs } from "../lib/prefs";
import { IconFamily, IconMe, IconToday } from "./Icons";

export default function Shell() {
  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  return (
    <>
      <div className="app-shell house-shell">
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
