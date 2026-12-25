import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, setToken } from "../lib/api";
import { applyPrefs } from "../lib/prefs";

export default function Auth({ mode, onReady }) {
  const signup = mode === "signup";
  const [name, setName] = useState("");
  const [adult, setAdult] = useState(false);
  const [language, setLanguage] = useState("en");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const joining = Boolean(sessionStorage.getItem("gkg_invite"));

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  async function submit(event) {
    event.preventDefault();
    if (signup && !adult) {
      setError("Please confirm you are 18 or older.");
      return;
    }
    if (!name.trim()) {
      setError("Please enter your name.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await api("/auth/demo", {
        method: "POST",
        body: { display_name: name.trim() },
      });
      setToken(data.token);
      await api("/me", {
        method: "PATCH",
        body: signup
          ? { language, adult_confirmed: true }
          : { adult_confirmed: true },
      });
      onReady();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="landing auth-page">
      <nav className="landing-nav">
        <Link className="brand" to="/">
          <img src="/mark.svg" alt="" />
          Ghar Ki Gita
        </Link>
        <Link className="text-link" to={signup ? "/login" : "/signup"}>
          {signup ? "Log in" : "Sign up"}
        </Link>
      </nav>

      <section className="auth-split">
        <figure className="auth-drawing">
          <img
            src={signup ? "/art/family-circle.webp" : "/art/krishna-flute.webp"}
            alt={signup ? "Hand-drawn family sitting together" : "Hand-drawn Krishna playing the flute"}
          />
        </figure>

        <form className="auth-card" onSubmit={submit}>
          <p className="kicker">{signup ? "Sign up" : "Log in"}</p>
          <h1 className="display display-lg">
            {signup ? "Open a new house" : "Welcome back"}
          </h1>
          <p className="lede">
            {signup
              ? "Create an account to read, ask the family, and keep their voices."
              : "Enter the name you use in the house. Local demo sign-in is on until Google login is connected."}
          </p>
          {joining ? <p className="fine">After this, you can ask to join the family invite.</p> : null}

          <label className="field">
            <span>Your name</span>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={signup ? "Asha" : "The name you use"}
              autoFocus
            />
          </label>

          {signup ? (
            <>
              <label className="field">
                <span>Language</span>
                <select value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                </select>
              </label>
              <label className="check">
                <input type="checkbox" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
                <span>I am 18 or older</span>
              </label>
            </>
          ) : null}

          {error ? <p className="fine">{error}</p> : null}
          <button className="btn wide" disabled={busy} type="submit">
            {busy ? "Opening…" : signup ? "Create account" : "Log in"}
          </button>
          <p className="fine">
            {signup ? (
              <>Already have an account? <Link to="/login">Log in</Link></>
            ) : (
              <>New here? <Link to="/signup">Sign up</Link></>
            )}
          </p>
        </form>
      </section>
    </main>
  );
}
