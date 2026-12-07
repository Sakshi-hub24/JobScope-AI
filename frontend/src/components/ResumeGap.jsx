import { useState } from "react";

const SAMPLE =
  "Software developer with 2 years of experience in Python, SQL and React. Built REST APIs and deployed with Docker.";

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function findSkills(text, skills) {
  const t = text.toLowerCase();
  return skills.filter((s) =>
    new RegExp(`(?<![a-z0-9])${escapeRe(s.name.toLowerCase())}(?![a-z0-9])`).test(t)
  );
}

export default function ResumeGap({ skills }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);

  function analyze() {
    const have = findSkills(text, skills);
    const haveNames = new Set(have.map((s) => s.name));
    // skills arrive sorted by demand, so the first missing ones are the most in-demand
    const missing = skills.filter((s) => !haveNames.has(s.name)).slice(0, 8);
    setResult({ have: have.map((s) => s.name), missing: missing.map((s) => s.name) });
  }

  return (
    <div className="stack">
      <label className="sr-only" htmlFor="resume-text">Resume text</label>
      <textarea
        id="resume-text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Paste your resume text here..."
      />
      <button type="button" className="link-btn" onClick={() => setText(SAMPLE)}>
        Try a sample resume
      </button>
      <button type="button" className="btn-primary" onClick={analyze} disabled={!text.trim()}>
        Analyze my resume
      </button>
      {result && (
        <>
          <Chips title="Skills you have" items={result.have} color="var(--mint)" />
          <Chips title="In-demand skills you're missing" items={result.missing} color="var(--yellow-soft)" />
        </>
      )}
    </div>
  );
}

function Chips({ title, items, color }) {
  return (
    <div>
      <div className="label" style={{ marginBottom: 6 }}>{title}</div>
      <div className="chips">
        {items.length === 0 && <span className="muted">None found</span>}
        {items.map((s) => (
          <span key={s} className="tag" style={{ background: color }}>{s}</span>
        ))}
      </div>
    </div>
  );
}
