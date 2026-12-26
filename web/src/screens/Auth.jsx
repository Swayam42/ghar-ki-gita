import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, setToken } from "../lib/api";
import { loadAuthConfig, startGoogleSignIn } from "../lib/cloud";
import { applyPrefs } from "../lib/prefs";

export default function Auth({ mode, onReady }) {
  const signup = mode === "signup";
  const finish = mode === "finish";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [code, setCode] = useState("");
  const [adult, setAdult] = useState(false);
  const [language, setLanguage] = useState("en");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [google, setGoogle] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [olderAccount, setOlderAccount] = useState(false);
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
    if ((signup || finish || olderAccount) && !name.trim()) {
      setError("Please enter your name.");
      return;
    }
    if (!finish && !email.trim()) {
      setError("Please enter your email.");
      return;
    }
    if (!finish && password.length < 8) {
      setError("Use a password with at least 8 characters.");
      return;
    }
    if ((signup || olderAccount) && password !== confirm) {
      setError("The two passwords do not match.");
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
          body: {
            display_name: name.trim(),
            email: email.trim(),
            password,
            language,
            adult_confirmed: true,
          },
        });
        setToken(data.token);
        onReady();
        return;
      }
      if (olderAccount) {
        const data = await api("/auth/upgrade", {
          method: "POST",
          body: {
            display_name: name.trim(),
            login_code: code.trim(),
            email: email.trim(),
            password,
          },
        });
        setToken(data.token);
        onReady();
        return;
      }
      const data = await api("/auth/login", {
        method: "POST",
        body: { email: email.trim(), password },
      });
      setToken(data.token);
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
          <p className="kicker">{finish ? "One last step" : signup ? "Sign up" : olderAccount ? "Older account" : "Log in"}</p>
          <h1 className="display display-lg">
            {finish ? "Finish your account" : signup ? "Open a new house" : olderAccount ? "Move to email login" : "Welcome back"}
          </h1>
          <p className="lede">
            {finish
              ? "Tell the family the name they know, and confirm you are 18 or older."
              : signup
                ? "Use your email and a password you choose. You stay signed in on this phone."
                : google
                  ? "Continue with the Google account you used before."
                  : olderAccount
                    ? "Enter the older name and return code once, then choose an email and password for later."
                    : "Log in with the email and password from when you signed up. Logging in never creates a new account."}
          </p>
          {joining ? <p className="fine">After this, you can ask to join the family.</p> : null}

          {google && !finish ? (
            <button className="btn wide" type="button" disabled={busy} onClick={googleEnter}>
              {busy ? "Opening Google…" : "Continue with Google"}
            </button>
          ) : null}

          {!google || finish ? (
            <>
              {signup || finish || olderAccount ? (
                <label className="field">
                  <span>Your name</span>
                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Asha"
                    autoComplete="name"
                    autoFocus
                  />
                </label>
              ) : null}

              {olderAccount ? (
                <label className="field">
                  <span>Older return code</span>
                  <input
                    value={code}
                    onChange={(e) => setCode(e.target.value.toUpperCase())}
                    placeholder="ABCD-EFGH"
                    autoCapitalize="characters"
                    autoCorrect="off"
                    spellCheck="false"
                    autoComplete="off"
                  />
                </label>
              ) : null}

              {!finish ? (
                <label className="field">
                  <span>Email</span>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@family.com"
                    autoComplete="email"
                    autoFocus={!signup && !olderAccount}
                  />
                </label>
              ) : null}

              {!finish ? (
                <label className="field">
                  <span>Password</span>
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="At least 8 characters"
                    autoComplete={signup || olderAccount ? "new-password" : "current-password"}
                  />
                </label>
              ) : null}

              {signup || olderAccount ? (
                <label className="field">
                  <span>Confirm password</span>
                  <input
                    type={showPassword ? "text" : "password"}
                    value={confirm}
                    onChange={(e) => setConfirm(e.target.value)}
                    autoComplete="new-password"
                  />
                </label>
              ) : null}

              {!finish ? (
                <label className="check">
                  <input type="checkbox" checked={showPassword} onChange={(e) => setShowPassword(e.target.checked)} />
                  <span>Show password</span>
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
                {busy ? "Opening…" : finish ? "Enter the house" : signup ? "Create account" : olderAccount ? "Save email login" : "Log in"}
              </button>
            </>
          ) : error ? <p className="fine">{error}</p> : null}

          {!finish && !signup && !google ? (
            <button className="btn ghost wide" type="button" onClick={() => { setOlderAccount((value) => !value); setError(""); }}>
              {olderAccount ? "Use email and password" : "I signed up earlier with a return code"}
            </button>
          ) : null}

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
