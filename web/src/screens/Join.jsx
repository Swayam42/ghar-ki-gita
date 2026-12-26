import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, getToken } from "../lib/api";
import { rememberFamily } from "../lib/family";
import { applyPrefs } from "../lib/prefs";

function inviteToken(hash) {
  if (hash) {
    sessionStorage.setItem("gkg_invite", hash);
    window.history.replaceState(null, "", window.location.pathname);
    return hash;
  }
  return sessionStorage.getItem("gkg_invite") || "";
}

export default function Join({ onNeedAuth }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState("");
  const [code, setCode] = useState(sessionStorage.getItem("gkg_join_code") || "");
  const [showCode, setShowCode] = useState(Boolean(sessionStorage.getItem("gkg_join_code")));
  const [busy, setBusy] = useState(false);
  const hash = typeof window !== "undefined" ? window.location.hash.replace("#", "") : "";

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  useEffect(() => {
    const token = inviteToken(hash);
    if (!getToken()) {
      const path = slug ? `/join/${slug}` : "/join";
      sessionStorage.setItem("gkg_join_path", path);
      onNeedAuth();
      navigate(token ? "/signup" : "/login", { replace: true });
      return;
    }
    if (token) {
      setBusy(true);
      api("/join", { method: "POST", body: { token, slug } })
        .then((data) => {
          sessionStorage.removeItem("gkg_invite");
          sessionStorage.removeItem("gkg_join_path");
          rememberFamily(data.family_id);
          setStatus(data.status === "active" ? `You are in ${data.name}.` : `Request sent to ${data.name}.`);
          setTimeout(() => navigate("/family"), 700);
        })
        .catch((err) => {
          sessionStorage.removeItem("gkg_join_path");
          setStatus(err.message);
        })
        .finally(() => setBusy(false));
    }
  }, [slug, navigate, onNeedAuth, hash]);

  async function submit(event) {
    event.preventDefault();
    if (!code.trim()) {
      setStatus("Enter the family code.");
      return;
    }
    setBusy(true);
    setStatus("");
    try {
      const data = await api("/join", { method: "POST", body: { code: code.trim() } });
      sessionStorage.removeItem("gkg_join_code");
      sessionStorage.removeItem("gkg_join_path");
      rememberFamily(data.family_id);
      setStatus(data.status === "active" ? `You are in ${data.name}.` : `Request sent to ${data.name}.`);
      setTimeout(() => navigate("/family"), 700);
    } catch (err) {
      setStatus(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (hash || sessionStorage.getItem("gkg_invite") || (busy && !showCode)) {
    return (
      <main className="landing">
        <section className="band">
          <p className="kicker">Join</p>
          <h1 className="display display-lg">{status || "Joining the family…"}</h1>
        </section>
      </main>
    );
  }

  return (
    <main className="landing auth-page">
      <nav className="landing-nav">
        <Link className="brand" to="/">
          <img src="/mark.svg" alt="" />
          Ghar Ki Gita
        </Link>
      </nav>
      <section className="auth-split">
        <figure className="auth-drawing">
          <img src="/art/family-circle.webp" alt="Hand-drawn family sitting together" />
        </figure>
        <div className="auth-card">
          <p className="kicker">Join a family</p>
          <h1 className="display display-lg">Open the link they sent</h1>
          <p className="lede">
            Ask the keeper to send the join link on WhatsApp. Tap it, fill in your details, and you are in.
          </p>
          {showCode ? (
            <form className="stack" onSubmit={submit}>
              <label className="field">
                <span>Backup family code</span>
                <input
                  value={code}
                  onChange={(e) => setCode(e.target.value.toUpperCase())}
                  placeholder="ABCD-EFGH"
                  autoCapitalize="characters"
                  autoCorrect="off"
                  spellCheck="false"
                  autoFocus
                />
              </label>
              {status ? <p className="fine">{status}</p> : null}
              <button className="btn wide" disabled={busy} type="submit">
                {busy ? "Asking…" : "Ask to join"}
              </button>
            </form>
          ) : (
            <button className="btn ghost wide" type="button" onClick={() => setShowCode(true)}>
              I was given a code instead
            </button>
          )}
        </div>
      </section>
    </main>
  );
}
