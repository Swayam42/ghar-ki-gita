import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PageSkeleton } from "../components/Skeleton";
import { api, setToken } from "../lib/api";
import { signOutCloud } from "../lib/cloud";
import { getTextScale, getTheme, setTextScale, setTheme } from "../lib/prefs";

const PRESETS = ["lotus", "diya", "peacock", "river", "mountain"];

export default function Me({ onSignOut }) {
  const navigate = useNavigate();
  const [me, setMe] = useState(null);
  const [exportNote, setExportNote] = useState("");
  const [text, setText] = useState(getTextScale());
  const [theme, setThemeState] = useState(getTheme());
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginNote, setLoginNote] = useState("");

  async function load() {
    setMe(await api("/me"));
  }

  useEffect(() => { load(); }, []);

  async function save(patch) {
    await api("/me", { method: "PATCH", body: patch });
    await load();
  }

  async function saveLogin(event) {
    event.preventDefault();
    setLoginNote("");
    try {
      await api("/me/login-details", { method: "POST", body: { email: email.trim(), password } });
      setPassword("");
      setLoginNote("Email login is saved. Use this email and password next time.");
      await load();
    } catch (err) {
      setLoginNote(err.message);
    }
  }

  async function exportFamily() {
    const family = me.memberships.find((item) => item.role === "keeper" && item.status === "active");
    if (!family) return;
    const job = await api(`/families/${family.family_id}/exports`, { method: "POST" });
    setExportNote("Preparing the archive…");
    for (let i = 0; i < 20; i += 1) {
      await new Promise((r) => setTimeout(r, 1000));
      const status = await api(`/families/${family.family_id}/exports/${job.id}`);
      if (status.download_url) {
        window.open(status.download_url, "_blank");
        setExportNote("Download started. The ZIP is not encrypted. Keep it private.");
        return;
      }
    }
    setExportNote("The archive is still being packed. Try again in a moment.");
  }

  if (!me) return <PageSkeleton />;
  const { profile } = me;

  return (
    <section className="stack">
      <div className="row">
        <div className="avatar" style={{ width: 64, height: 64, fontSize: "1.6rem" }}>
          {profile.display_name.slice(0, 1)}
        </div>
        <div>
          <p className="kicker">You</p>
          <h1 className="display display-lg">{profile.display_name}</h1>
        </div>
      </div>

      <div className="row">
        <div className="stat">
          <p className="kicker">Streak</p>
          <strong>{me.streak || 0}</strong>
        </div>
        <div className="stat">
          <p className="kicker">Read</p>
          <strong>{me.verses_read}</strong>
        </div>
      </div>

      <div className="card stack">
        <p className="kicker">Profile</p>
        <label className="field">
          <span>Name</span>
          <input defaultValue={profile.display_name} onBlur={(e) => save({ display_name: e.target.value })} />
        </label>
        {profile.email ? (
          <p className="fine">Login email: {profile.email}</p>
        ) : me.mode === "local" ? (
          <form className="stack" onSubmit={saveLogin}>
            <p className="fine">Add an email and password so you can log in later without a return code.</p>
            <label className="field">
              <span>Email</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
            </label>
            <label className="field">
              <span>Password</span>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
            </label>
            <button className="btn wide" type="submit">Save email login</button>
            {loginNote ? <p className="fine">{loginNote}</p> : null}
          </form>
        ) : null}
        <label className="field">
          <span>Language</span>
          <select value={profile.language} onChange={(e) => save({ language: e.target.value })}>
            <option value="en">English</option>
            <option value="hi">Hindi</option>
          </select>
        </label>
        <label className="field">
          <span>Daily target</span>
          <input type="number" min="1" max="50" defaultValue={profile.daily_target} onBlur={(e) => save({ daily_target: Number(e.target.value) })} />
        </label>
        <div>
          <p className="fine">Avatar</p>
          <div className="chips" style={{ marginTop: 8 }}>
            {PRESETS.map((preset) => (
              <button key={preset} className={`chip ${profile.avatar_preset === preset ? "on" : ""}`} onClick={() => save({ avatar_preset: preset })}>
                {preset}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="card stack">
        <p className="kicker">Reading comfort</p>
        <div className="chips">
          {[["1", "Regular"], ["1.12", "Large"], ["1.25", "Larger"]].map(([value, label]) => (
            <button key={value} className={`chip ${text === value ? "on" : ""}`} onClick={() => { setTextScale(value); setText(value); }}>
              {label}
            </button>
          ))}
        </div>
        <div className="chips">
          {[["system", "System"], ["light", "Light"], ["dark", "Dark"]].map(([value, label]) => (
            <button key={value} className={`chip ${theme === value ? "on" : ""}`} onClick={() => { setTheme(value); setThemeState(value); }}>
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="card stack">
        <p className="kicker">Privacy</p>
        <p className="lede">Family recordings stay private. Verses and export are never behind payment.</p>
        <button className="btn wide" onClick={exportFamily}>Export family ZIP</button>
        {exportNote ? <p className="fine">{exportNote}</p> : null}
      </div>

      <button className="btn ghost wide" onClick={async () => {
        await signOutCloud();
        setToken(null);
        onSignOut();
        navigate("/", { replace: true });
        window.scrollTo(0, 0);
      }}>Sign out</button>
      <p className="fine">Bhagavad Gita verse data from <a href="https://readgita.com">readgita.com</a>.</p>
    </section>
  );
}
