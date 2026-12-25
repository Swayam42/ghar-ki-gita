import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, getToken } from "../lib/api";
import { applyPrefs } from "../lib/prefs";

export default function Join({ onNeedAuth }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState("");
  const [code, setCode] = useState(sessionStorage.getItem("gkg_join_code") || "");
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
    if (hash) sessionStorage.setItem("gkg_invite", hash);
    const token = sessionStorage.getItem("gkg_invite");
    const savedCode = sessionStorage.getItem("gkg_join_code");
    if (!getToken()) {
      const path = slug ? `/join/${slug}${hash ? `#${hash}` : ""}` : "/join";
      sessionStorage.setItem("gkg_join_path", path);
      onNeedAuth();
      navigate("/login", { replace: true });
      return;
    }
    if (token) {
      setBusy(true);
      api("/join", { method: "POST", body: { token, slug } })
        .then((data) => {
          sessionStorage.removeItem("gkg_invite");
          sessionStorage.removeItem("gkg_join_path");
          setStatus(data.status === "pending" ? `Request sent to ${data.name}.` : `You are in ${data.name}.`);
          setTimeout(() => navigate("/family"), 900);
        })
        .catch((err) => {
          sessionStorage.removeItem("gkg_join_path");
          setStatus(err.message);
        })
        .finally(() => setBusy(false));
      return;
    }
    if (savedCode && !slug) {
      setCode(savedCode);
    }
    setStatus("");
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
      setStatus(data.status === "pending" ? `Request sent to ${data.name}.` : `You are in ${data.name}.`);
      setTimeout(() => navigate("/family"), 900);
    } catch (err) {
      setStatus(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (hash || sessionStorage.getItem("gkg_invite") || (busy && !code)) {
    return (
      <main className="landing">
        <section className="band">
          <p className="kicker">Join</p>
          <h1 className="display display-lg">{status || "Asking to join…"}</h1>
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
        <form className="auth-card" onSubmit={submit}>
          <p className="kicker">Join a family</p>
          <h1 className="display display-lg">Enter the family code</h1>
          <p className="lede">
            The keeper shares this short code. You stay outside until they approve you. A wrong code shows nothing private.
          </p>
          <label className="field">
            <span>Family code</span>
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
      </section>
    </main>
  );
}
