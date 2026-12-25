import { useEffect } from "react";

export default function DoneToast({ open, text, onClose }) {
  useEffect(() => {
    if (!open) return undefined;
    const timer = setTimeout(onClose, 2800);
    return () => clearTimeout(timer);
  }, [open]);

  if (!open) return null;

  return (
    <div className="done-toast" role="status" aria-live="polite">
      <span className="done-toast-mark" aria-hidden="true" />
      <p>{text}</p>
    </div>
  );
}
