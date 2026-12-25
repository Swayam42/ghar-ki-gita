import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, setToken } from "../lib/api";
import { loadAuthConfig, startGoogleSignIn } from "../lib/cloud";
import { applyPrefs } from "../lib/prefs";

export default function Auth({ mode, onReady }) {
  const signup = mode === "signup";
  const finish = mode === "finish";
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [adult, setAdult] = useState(false);
  const [language, setLanguage] = useState("en");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [savedCode, setSavedCode] = useState("");
  const [google, setGoogle] = useState(false);
  const joining = Boolean(sessionStorage.getItem("gkg_invite") || sessionStorage.getItem("gkg_join_code"));

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    loadAuthConfig().then((config) => setGoogle(Boolean(config.google)));
    if (finish) {
      api("/me").then((me) => {
        setName(me.profile.display_name === "Family member" ? "" : me.profile.display_name);
        setLanguage(me.profile.language || "en");
      }).catch(() => {});
    }
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, [finish]);

  async function googleEnter() {
    setBusy(true);
    setError("");
    try {
      sessionStorage.setItem("gkg_after_auth", signup ? "/signup" : "/login");
      await startGoogleSignIn();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  async function submit(event) {
    event.preventDefault();
    if ((signup || finish) && !adult) {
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
      if (finish) {
        await api("/me", {
          method: "PATCH",
          body: { display_name: name.trim(), language, adult_confirmed: true },
        });
        onReady();
        return;
      }
      if (signup) {
        const data = await api("/auth/signup", {
          method: "POST",
          body: { display_name: name.trim(), language, adult_confirmed: true },
        });
        setToken(data.token);
        setSavedCode(data.login_code);
        return;
      }
      const data = await api("/auth/login", {
        method: "POST",
        body: { display_name: name.trim(), login_code: code.trim() || null },
      });
      setToken(data.token);
      if (data.login_code) {
        setSavedCode(data.login_code);
        return;
      }
      onReady();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (savedCode) {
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
            <p className="kicker">Save this</p>
            <h1 className="display display-lg">Your return code</h1>
            <p className="lede">
              Log in later with your name and this code. It is the key to this account on this house.
            </p>
            <p className="family-code">{savedCode}</p>
            <button
              className="btn wide"
              type="button"
              onClick={() => navigator.clipboard.writeText(savedCode).catch(() => {})}
            >
              Copy return code
            </button>
            <button className="btn saffron wide" type="button" onClick={onReady}>
              I saved it. Enter the house
            </button>
          </div>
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
        {finish ? null : (
          <Link className="text-link" to={signup ? "/login" : "/signup"}>
            {signup ? "Log in" : "Sign up"}
          </Link>
        )}
      </nav>

      <section className="auth-split">
        <figure className="auth-drawing">
          <img
            src={signup || finish ? "/art/family-circle.webp" : "/art/krishna-flute.webp"}
            alt={signup || finish ? "Hand-drawn family sitting together" : "Hand-drawn Krishna playing the flute"}
          />
        </figure>

        <form className="auth-card" onSubmit={submit}>
          <p className="kicker">{finish ? "One last step" : signup ? "Sign up" : "Log in"}</p>
          <h1 className="display display-lg">
            {finish ? "Finish your account" : signup ? "Open a new house" : "Welcome back"}
          </h1>
          <p className="lede">
            {finish
              ? "Tell the family the name they know, and confirm you are 18 or older."
              : signup
                ? "Create an account to read, ask the family, and keep their voices."
                : google
                  ? "Continue with the Google account you used before."
                  : "Enter the name and return code from when you signed up. Logging in never creates a new account."}
          </p>
          {joining ? <p className="fine">After this, you can ask to join the family.</p> : null}

          {google && !finish ? (
            <button className="btn wide" type="button" disabled={busy} onClick={googleEnter}>
              {busy ? "Opening Google…" : "Continue with Google"}
            </button>
          ) : null}

          {!google || finish ? (
            <>
              <label className="field">
                <span>Your name</span>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={signup ? "Asha" : "The name you signed up with"}
                  autoFocus
                />
              </label>

              {!signup && !finish ? (
                <label className="field">
                  <span>Return code</span>
                  <input
                    value={code}
                    onChange={(e) => setCode(e.target.value.toUpperCase())}
                    placeholder="ABCD-EFGH"
                    autoCapitalize="characters"
                    autoCorrect="off"
                    spellCheck="false"
                  />
                </label>
              ) : null}

              {signup || finish ? (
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
                {busy ? "Opening…" : finish ? "Enter the house" : signup ? "Create account" : "Log in"}
              </button>
            </>
          ) : error ? <p className="fine">{error}</p> : null}

          {finish ? null : (
            <p className="fine">
              {signup ? (
                <>Already have an account? <Link to="/login">Log in</Link></>
              ) : (
                <>New here? <Link to="/signup">Sign up</Link></>
              )}
            </p>
          )}
        </form>
      </section>
    </main>
  );
}
