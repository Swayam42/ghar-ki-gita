import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Reveal from "../components/Reveal";
import { api } from "../lib/api";
import { applyPrefs } from "../lib/prefs";

const FEATURES = [
  ["Today", "One verse each morning, with Sanskrit, meaning, and an everyday example."],
  ["Listen", "Hear the verse when reading is hard. The phone can speak if a clip is not ready."],
  ["Done", "Mark the reading finished. Progress stays on the chapter list."],
  ["Ask", "Send one question to the family about how they have lived the teaching."],
  ["Elder link", "An elder can open one question, consent, and record without an account."],
  ["Keep the voice", "The original recording is saved. The family can play it later."],
  ["Private house", "Only approved family members can hear the memories."],
  ["Export", "The keeper can download a ZIP of the kept voices. Export stays free."],
];

export default function Landing() {
  const [sample, setSample] = useState(null);
  const joining = Boolean(sessionStorage.getItem("gkg_invite"));

  useEffect(() => {
    window.scrollTo(0, 0);
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    api("/verses/1").then(setSample).catch(() => setSample(null));
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  return (
    <main className="landing">
      <nav className="landing-nav">
        <Link className="brand" to="/">
          <img src="/mark.svg" alt="" />
          Ghar Ki Gita
        </Link>
        <div className="nav-actions">
          <Link className="text-link" to="/login">Log in</Link>
          <Link className="btn" to="/signup">{joining ? "Sign up to join" : "Sign up"}</Link>
        </div>
      </nav>

      <section className="hero hero-split">
        <div className="hero-copy">
          <p className="kicker">A family Gita</p>
          <h1 className="display display-xl">Read a verse. Keep their voice.</h1>
          <p className="lede">
            Open the Gita at home. Ask the people who raised you how they have lived a teaching.
            Their recording stays with the family.
          </p>
          <div className="hero-actions">
            <Link className="btn wide" to="/signup">{joining ? "Continue to join" : "Create a family account"}</Link>
            <Link className="btn ghost wide" to="/login">I already have an account</Link>
          </div>
        </div>
        <figure className="hero-drawing">
          <img src="/art/krishna-flute.webp" alt="Hand-drawn Krishna playing the flute" />
        </figure>
      </section>

      <section className="band story-row">
        <Reveal>
          <figure className="ink-drawing">
            <img src="/art/shrine.webp" alt="Hand-drawn home shrine with Krishna and a devotee" />
          </figure>
        </Reveal>
        <Reveal delay={80}>
          <p className="kicker">The teaching</p>
          <h2 className="display display-lg">Seven hundred verses, kept close.</h2>
          <p className="lede">
            Each verse keeps Sanskrit, a plain meaning, and an everyday example.
            Read it, listen if you wish, then ask how it has lived in the house.
          </p>
        </Reveal>
      </section>

      <section className="band">
        <Reveal>
          {sample ? (
            <div className="sample">
              <p className="kicker">A first verse</p>
              <p className="sanskrit">{sample.sanskrit}</p>
              {sample.iast ? <p className="iast">{sample.iast}</p> : null}
              <p className="lede">{sample.meaning}</p>
            </div>
          ) : (
            <div className="skeleton" style={{ height: 120 }} />
          )}
        </Reveal>
      </section>

      <section className="band story-row reverse">
        <Reveal>
          <figure className="ink-drawing wide-drawing">
            <img src="/art/family-circle.webp" alt="Hand-drawn family of three generations sitting together" />
          </figure>
        </Reveal>
        <Reveal delay={80}>
          <p className="kicker">The family</p>
          <h2 className="display display-lg">The people who can answer.</h2>
          <p className="lede">
            A grandmother, a parent, a child who has grown up. One question goes out.
            One voice comes back. The house keeps it.
          </p>
        </Reveal>
      </section>

      <section className="band">
        <Reveal>
          <p className="kicker">What the house holds</p>
          <h2 className="display display-lg">Read, ask, keep.</h2>
          <div className="feature-list">
            {FEATURES.map(([title, body]) => (
              <article className="feature-row" key={title}>
                <h3>{title}</h3>
                <p>{body}</p>
              </article>
            ))}
          </div>
        </Reveal>
      </section>

      <section className="band story-row">
        <Reveal>
          <figure className="ink-drawing">
            <img src="/art/vishvarupa.webp" alt="Hand-drawn cosmic form from the Bhagavad Gita" />
          </figure>
        </Reveal>
        <Reveal delay={80}>
          <p className="kicker">Begin</p>
          <h2 className="display display-lg">The house opens with one verse.</h2>
          <p className="lede">Accounts are 18+. Family voices stay private. Google sign-in comes later. Local demo sign-in is on for now.</p>
          <div className="hero-actions" style={{ marginTop: 18 }}>
            <Link className="btn" to="/signup">Sign up</Link>
            <Link className="btn ghost" to="/login">Log in</Link>
          </div>
        </Reveal>
      </section>

      <p className="fine landing-foot">
        Bhagavad Gita verse data from <a href="https://readgita.com">readgita.com</a>.
      </p>
    </main>
  );
}
