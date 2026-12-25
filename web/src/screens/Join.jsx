import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, getToken } from "../lib/api";
import { applyPrefs } from "../lib/prefs";

export default function Join({ onNeedAuth }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState("Saving your invite…");

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  useEffect(() => {
    const hash = window.location.hash.replace("#", "");
    if (hash) sessionStorage.setItem("gkg_invite", hash);
    const token = sessionStorage.getItem("gkg_invite");
    if (!getToken()) {
      sessionStorage.setItem("gkg_join_path", `/join/${slug}${hash ? `#${hash}` : ""}`);
      onNeedAuth();
      navigate("/login", { replace: true });
      setStatus("Log in to ask to join this family.");
      return;
    }
    if (!token) {
      sessionStorage.removeItem("gkg_join_path");
      setStatus("This invite is missing its secret.");
      return;
    }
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
      });
  }, [slug, navigate, onNeedAuth]);

  return (
    <main className="landing">
      <section className="band">
        <p className="kicker">Join</p>
        <h1 className="display display-lg">{status}</h1>
      </section>
    </main>
  );
}
