import { useState } from "react";
import AudioPlayer from "./AudioPlayer";
import TranslateToggle from "./TranslateToggle";
import { api } from "../lib/api";

function groupByVerse(memories) {
  const verses = [];
  const index = new Map();
  for (const question of memories) {
    const key = `${question.chapter}.${question.verse}`;
    if (!index.has(key)) {
      const folder = { key, chapter: question.chapter, verse: question.verse, verse_id: question.verse_id, questions: [] };
      index.set(key, folder);
      verses.push(folder);
    }
    index.get(key).questions.push(question);
  }
  return verses;
}

function groupByMember(questions) {
  const members = [];
  const index = new Map();
  for (const question of questions) {
    for (const answer of question.answers || []) {
      const name = answer.speaker_name || "Family";
      if (!index.has(name)) {
        const folder = { name, answers: [] };
        index.set(name, folder);
        members.push(folder);
      }
      index.get(name).answers.push({ question, answer });
    }
  }
  return members;
}

export default function VerseFolders({
  memories,
  family,
  language,
  onRefresh,
  onAnswer,
}) {
  const verses = groupByVerse(memories);
  const [openVerse, setOpenVerse] = useState(verses[0]?.key || "");
  const [openMember, setOpenMember] = useState("");

  if (!verses.length) {
    return (
      <div className="empty">
        <p className="kicker">Voices</p>
        <p className="lede" style={{ marginTop: 8 }}>No voices yet. Open a verse and ask how the family has lived it.</p>
      </div>
    );
  }

  return (
    <div className="verse-folders">
      <p className="kicker">Kept under each verse</p>
      {verses.map((folder) => {
        const members = groupByMember(folder.questions);
        const open = openVerse === folder.key;
        return (
          <section className={`verse-folder ${open ? "open" : ""}`} key={folder.key}>
            <button
              type="button"
              className="folder-head"
              onClick={() => {
                setOpenVerse(open ? "" : folder.key);
                setOpenMember("");
              }}
            >
              <span>
                <strong>{folder.key}</strong>
                <em>{members.length ? `${members.length} ${members.length === 1 ? "voice" : "voices"}` : "Waiting"}</em>
              </span>
              <i>{open ? "–" : "+"}</i>
            </button>
            {open ? (
              <div className="folder-body">
                {folder.questions.map((question) => (
                  <p className="fine folder-question" key={question.id}>{question.body}</p>
                ))}
                {members.map((member) => {
                  const memberKey = `${folder.key}:${member.name}`;
                  const memberOpen = openMember === memberKey;
                  return (
                    <div className={`member-folder ${memberOpen ? "open" : ""}`} key={memberKey}>
                      <button
                        type="button"
                        className="folder-head"
                        onClick={() => setOpenMember(memberOpen ? "" : memberKey)}
                      >
                        <span className="row">
                          <span className="avatar">{member.name.slice(0, 1)}</span>
                          <span>
                            <strong>{member.name}</strong>
                            <em>{member.answers.length} shared</em>
                          </span>
                        </span>
                        <i>{memberOpen ? "–" : "+"}</i>
                      </button>
                      {memberOpen ? (
                        <div className="folder-body">
                          {member.answers.map(({ question, answer }) => (
                            <article className="memory-card" key={answer.id}>
                              <div className="fine">{answer.status.replace("_", " ")}</div>
                              {answer.audio_url ? <AudioPlayer src={answer.audio_url} label={`Play ${answer.speaker_name}`} /> : null}
                              {answer.transcript ? (
                                <TranslateToggle familyId={family.id} answer={answer} language={language} />
                              ) : (
                                <p className="fine">The voice is saved. Transcript is still being written.</p>
                              )}
                              {family.role === "keeper" && answer.status === "pending_review" ? (
                                <button
                                  className="btn ghost"
                                  type="button"
                                  onClick={async () => {
                                    await api(`/families/${family.id}/answers/${answer.id}/approve`, { method: "POST" });
                                    await onRefresh();
                                  }}
                                >
                                  Keep this voice
                                </button>
                              ) : null}
                              {onAnswer ? (
                                <button className="text-link" type="button" onClick={() => onAnswer(question)}>
                                  Answer this question
                                </button>
                              ) : null}
                            </article>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  );
                })}
                {!members.length && onAnswer ? (
                  <button className="btn ghost" type="button" onClick={() => onAnswer(folder.questions[0])}>
                    Answer in your voice
                  </button>
                ) : null}
              </div>
            ) : null}
          </section>
        );
      })}
    </div>
  );
}
