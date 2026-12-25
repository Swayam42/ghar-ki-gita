import { useState } from "react";
import { api, setToken } from "../lib/api";

export default function Welcome({ onReady }) {
  const [name, setName] = useState("");
  const [adult, setAdult] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function enter(event) {
    event.preventDefault();
    if (!adult) {
      setError("Please confirm you are 18 or older.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await api("/auth/signup", {
        method: "POST",
        body: { display_name: name || "Family member", adult_confirmed: true },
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
    <main className="welcome">
      <p className="kicker">A family Gita</p>
      <h1 className="display display-xl">Read a verse.<br />Keep their voice.</h1>
      <p className="lede">Ask the people who raised you how they have lived a teaching. Their recording stays in the family.</p>
      <form className="stack" onSubmit={enter} style={{ marginTop: 28, maxWidth: 420 }}>
        <label className="field">
          <span>Your name</span>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Asha" />
        </label>
        <label className="row">
          <input type="checkbox" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
          <span>I am 18 or older</span>
        </label>
        {error ? <p className="fine">{error}</p> : null}
        <button className="btn saffron wide" disabled={busy} type="submit">Enter the house</button>
        <p className="fine">Local demo sign-in is on until Google login is connected. Verse text from readgita.com.</p>
      </form>
    </main>
  );
}
