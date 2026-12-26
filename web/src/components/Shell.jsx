import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import InstallPrompt from "./InstallPrompt";
import { applyPrefs } from "../lib/prefs";
import { api } from "../lib/api";
import { IconFamily, IconMe, IconToday } from "./Icons";

function placeName(pathname) {
  if (pathname === "/") return "Today";
  if (pathname.startsWith("/verse/")) return "Verse";
  if (pathname.startsWith("/chapter/")) return "Chapter";
  if (pathname === "/chapters") return "Verses";
  if (pathname === "/family") return "Family";
  if (pathname === "/me") return "You";
  return "House";
}

function canGoBack(pathname) {
  return pathname !== "/" && pathname !== "/family" && pathname !== "/me";
}

export default function Shell() {
  const location = useLocation();
  const navigate = useNavigate();
  const [compact, setCompact] = useState(false);
  const title = placeName(location.pathname);

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  useEffect(() => {
    function onScroll() {
      setCompact(window.scrollY > 28);
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
    setCompact(false);
  }, [location.pathname]);

  useEffect(() => {
    const id = window.setInterval(() => {
      api("/me").catch(() => {});
    }, 20000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <>
      <div className={`app-shell house-shell ${compact ? "is-compact" : ""}`}>
        <header className={`topbar ${compact ? "is-compact" : ""}`}>
          <div className="topbar-left">
            {canGoBack(location.pathname) ? (
              <button className="top-back" type="button" onClick={() => navigate(-1)} aria-label="Back">
                ←
              </button>
            ) : (
              <Link className="brand" to="/">
                <img src="/mark.svg" alt="" />
                <span>Ghar Ki Gita</span>
              </Link>
            )}
          </div>
          <p className="top-place">{title}</p>
          <Link className="top-link" to="/chapters">Verses</Link>
        </header>
        <InstallPrompt />
        <div className="page-flow" key={location.pathname}>
          <Outlet />
        </div>
      </div>
      <nav className={`dock ${compact ? "is-compact" : ""}`} aria-label="Main">
        <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
          <IconToday />
          <span>Today</span>
        </NavLink>
        <NavLink to="/family" className={({ isActive }) => (isActive ? "active" : "")}>
          <IconFamily />
          <span>Family</span>
        </NavLink>
        <NavLink to="/me" className={({ isActive }) => (isActive ? "active" : "")}>
          <IconMe />
          <span>Me</span>
        </NavLink>
      </nav>
    </>
  );
}
