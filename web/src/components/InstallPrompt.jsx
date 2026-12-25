import { useEffect, useState } from "react";

export default function InstallPrompt() {
  const [event, setEvent] = useState(null);
  const [hidden, setHidden] = useState(localStorage.getItem("gkg_install_hide") === "1");

  useEffect(() => {
    function onPrompt(e) {
      e.preventDefault();
      setEvent(e);
    }
    window.addEventListener("beforeinstallprompt", onPrompt);
    return () => window.removeEventListener("beforeinstallprompt", onPrompt);
  }, []);

  if (!event || hidden) return null;

  return (
    <div className="install">
      <div>
        <strong>Install Ghar Ki Gita</strong>
        <div className="fine">Keep the house on your home screen.</div>
      </div>
      <div className="row">
        <button
          className="btn saffron"
          onClick={async () => {
            event.prompt();
            await event.userChoice;
            setEvent(null);
          }}
        >
          Install
        </button>
        <button
          className="btn ghost"
          onClick={() => {
            localStorage.setItem("gkg_install_hide", "1");
            setHidden(true);
          }}
        >
          Later
        </button>
      </div>
    </div>
  );
}
