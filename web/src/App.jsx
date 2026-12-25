import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Shell from "./components/Shell";
import { api, getToken } from "./lib/api";
import Chapter from "./screens/Chapter";
import Chapters from "./screens/Chapters";
import Elder from "./screens/Elder";
import Family from "./screens/Family";
import Join from "./screens/Join";
import Auth from "./screens/Auth";
import Landing from "./screens/Landing";
import Me from "./screens/Me";
import Today from "./screens/Today";
import Verse from "./screens/Verse";

export default function App() {
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(Boolean(getToken()));
  const location = useLocation();
  const publicElder = location.pathname.startsWith("/elder");

  useEffect(() => {
    if (!getToken()) {
      setReady(true);
      return;
    }
    api("/me")
      .then(() => setAuthed(true))
      .catch(() => setAuthed(false))
      .finally(() => setReady(true));
  }, []);

  if (!ready) {
    return (
      <main className="splash">
        <div>
          <img className="splash-mark" src="/mark.svg" alt="" />
          <p>Opening the house…</p>
        </div>
      </main>
    );
  }

  if (publicElder) {
    return (
      <Routes>
        <Route path="/elder" element={<Elder />} />
      </Routes>
    );
  }

  if (!authed) {
    return (
      <Routes>
        <Route path="/join/:slug" element={<Join onNeedAuth={() => setAuthed(false)} />} />
        <Route path="/login" element={<Auth mode="login" onReady={() => { setAuthed(true); setReady(true); }} />} />
        <Route path="/signup" element={<Auth mode="signup" onReady={() => { setAuthed(true); setReady(true); }} />} />
        <Route path="/" element={<Landing />} />
        <Route path="*" element={<Landing />} />
      </Routes>
    );
  }

  const pendingJoin = sessionStorage.getItem("gkg_join_path");
  if (pendingJoin && !location.pathname.startsWith("/join/")) {
    return <Navigate to={pendingJoin.split("#")[0]} replace />;
  }

  return (
    <Routes>
      <Route path="/join/:slug" element={<Join onNeedAuth={() => setAuthed(false)} />} />
      <Route element={<Shell />}>
        <Route path="/" element={<Today />} />
        <Route path="/chapters" element={<Chapters />} />
        <Route path="/chapter/:chapter" element={<Chapter />} />
        <Route path="/verse/:id" element={<Verse />} />
        <Route path="/family" element={<Family />} />
        <Route path="/me" element={<Me onSignOut={() => setAuthed(false)} />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
