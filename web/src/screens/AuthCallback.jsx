import { useEffect, useState } from "react";
import { finishGoogleSignIn } from "../lib/cloud";

export default function AuthCallback({ onReady }) {
  const [error, setError] = useState("");

  useEffect(() => {
    finishGoogleSignIn()
      .then(() => onReady())
      .catch((err) => setError(err.message));
  }, [onReady]);

  return (
    <main className="landing">
      <section className="band">
        <p className="kicker">Sign in</p>
        <h1 className="display display-lg">{error || "Opening the house…"}</h1>
      </section>
    </main>
  );
}
