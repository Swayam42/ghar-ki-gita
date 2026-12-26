import { useState } from "react";
import { api } from "../lib/api";

export default function PeopleRail({ family, meId, verse, onAsked }) {
  const [note, setNote] = useState("");
  const [busyId, setBusyId] = useState("");
  const members = (family?.members || []).filter((item) => item.status === "active");
  if (!members.length) return null;

  async function askPerson(member) {
    if (!family?.id || !verse?.id || member.user_id === meId) return;
    setBusyId(member.user_id);
    setNote("");
    try {
      await api(`/families/${family.id}/questions`, {
        method: "POST",
        body: {
          verse_id: verse.id,
          body: `${member.display_name}, how have you lived ${verse.chapter}.${verse.verse} with us?`,
        },
      });
      setNote(`Asked ${member.display_name} to share.`);
      onAsked?.();
    } catch (err) {
      setNote(err.message);
    } finally {
      setBusyId("");
    }
  }

  return (
    <div className="people-rail">
      <div className="people-rail-head">
        <p className="kicker">In the house</p>
        <span className="fine">{members.filter((item) => item.here).length} here now</span>
      </div>
      <div className="people-rail-scroll">
        {members.map((member) => {
          const mine = member.user_id === meId;
          return (
            <button
              key={member.user_id}
              type="button"
              className={`people-chip ${member.here ? "here" : ""}`}
              disabled={mine || busyId === member.user_id}
              onClick={() => askPerson(member)}
            >
              <span className="avatar">
                {member.display_name.slice(0, 1)}
                {member.here ? <i className="here-dot" /> : null}
              </span>
              <strong>{mine ? "You" : member.display_name}</strong>
              <em>{member.here ? (mine ? "Here" : "Ask to share") : "Away"}</em>
            </button>
          );
        })}
      </div>
      {note ? <p className="fine">{note}</p> : null}
    </div>
  );
}
