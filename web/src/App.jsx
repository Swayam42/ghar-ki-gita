import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Shell from "./components/Shell";
import { api, getToken } from "./lib/api";
import { refreshCloudSession } from "./lib/cloud";
import Chapter from "./screens/Chapter";
import Chapters from "./screens/Chapters";
import Elder from "./screens/Elder";
import Family from "./screens/Family";
import Join from "./screens/Join";
import Auth from "./screens/Auth";
import AuthCallback from "./screens/AuthCallback";
import Landing from "./screens/Landing";
import Me from "./screens/Me";
import Today from "./screens/Today";
import Verse from "./screens/Verse";

export default function App() {
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(Boolean(getToken()));
  const [adult, setAdult] = useState(true);
  const location = useLocation();
  const publicElder = location.pathname.startsWith("/elder");

  async function loadSession() {
    try {
      await refreshCloudSession();
    } catch {
      // Keep opening the app even if the backend is waking up or unreachable.
    }
    if (!getToken()) {
      setAuthed(false);
      setReady(true);
      return;
    }
    try {
      const me = await api("/me");
      setAuthed(true);
      setAdult(Boolean(me.profile.adult_confirmed_at));
    } catch {
      setAuthed(false);
    } finally {
      setReady(true);
    }
  }

  useEffect(() => {
    loadSession();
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
        <Route path="/join" element={<Join onNeedAuth={() => setAuthed(false)} />} />
        <Route path="/join/:slug" element={<Join onNeedAuth={() => setAuthed(false)} />} />
        <Route path="/auth/callback" element={<AuthCallback onReady={() => { loadSession(); }} />} />
        <Route path="/login" element={<Auth mode="login" onReady={() => { loadSession(); }} />} />
        <Route path="/signup" element={<Auth mode="signup" onReady={() => { loadSession(); }} />} />
        <Route path="/" element={<Landing />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    );
  }

  if (!adult) {
    return <Auth mode="finish" onReady={() => { setAdult(true); }} />;
  }

  const pendingJoin = sessionStorage.getItem("gkg_join_path");
  if (pendingJoin && !location.pathname.startsWith("/join")) {
    return <Navigate to={pendingJoin.split("#")[0]} replace />;
  }

  return (
    <Routes>
      <Route path="/join" element={<Join onNeedAuth={() => setAuthed(false)} />} />
      <Route path="/join/:slug" element={<Join onNeedAuth={() => setAuthed(false)} />} />
      <Route path="/auth/callback" element={<AuthCallback onReady={() => { loadSession(); }} />} />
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
