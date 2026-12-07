import { useMemo, useState } from "react";
import useJson from "../hooks/useJson";
import DataState from "../components/DataState";
import PageHeader from "../components/PageHeader";
import Panel from "../components/Panel";
import DataSources from "../components/DataSources";
import CountryNotice from "../components/CountryNotice";
import useCountry from "../hooks/useCountry";

const CLUSTER_COLORS = ["#F2694B", "#F5C451", "#7FD1AE", "#B7A9F0", "#8CB8E8"];

function Matcher({ data, country }) {
  const [picked, setPicked] = useState(new Set());

  const toggle = (name) => {
    const next = new Set(picked);
    next.has(name) ? next.delete(name) : next.add(name);
    setPicked(next);
  };

  const ranked = useMemo(() => {
    if (picked.size === 0) return [];
    return data.roles
      .map((r) => {
        const have = r.core_skills.filter((s) => picked.has(s));
        const missing = r.core_skills.filter((s) => !picked.has(s));
        const pct = r.core_skills.length
          ? Math.round((have.length / r.core_skills.length) * 100)
          : 0;
        return { ...r, missing, pct };
      })
      .sort((a, b) => b.pct - a.pct || b.job_count - a.job_count)
      .slice(0, 6);
  }, [picked, data.roles]);

  return (
    <div className="grid-main">
      <Panel title="Pick the skills you have" note={`${picked.size} selected`}>
        <div className="chips picker">
          {data.skills.map((s) => (
            <button
              type="button"
              key={s}
              className={"chip-btn" + (picked.has(s) ? " on" : "")}
              aria-pressed={picked.has(s)}
              onClick={() => toggle(s)}
            >
              {s}
            </button>
          ))}
        </div>
        {picked.size > 0 && (
          <button type="button" className="link-btn" onClick={() => setPicked(new Set())}>
            Clear all
          </button>
        )}
      </Panel>

      <Panel title="Roles you're closest to" note="by core skills">
        {ranked.length === 0 && (
          <p className="muted">Pick a few skills on the left to see which roles fit you.</p>
        )}
        <div className="stack">
          {ranked.map((r) => (
            <div key={r.name} className="role-card">
              <div className="role-top">
                <b>{r.name}</b>
                <span className="label">{r.pct}% match</span>
              </div>
              <span className="bar-track">
                <span className={"bar-fill" + (r.pct === 100 ? " top" : "")} style={{ width: `${r.pct}%` }} />
              </span>
              <p className="small">
                {r.job_count < 8
                  ? `Not enough postings in ${country}.`
                  : r.missing.length === 0
                  ? "You have all the core skills."
                  : r.median_salary_lpa == null
                    ? `${r.missing.length} skill${r.missing.length > 1 ? "s" : ""} away. Salary data is not available.`
                    : `${r.missing.length} skill${r.missing.length > 1 ? "s" : ""} away. Typical pay ${r.median_salary_lpa} LPA.`}
              </p>
              <div className="chips">
                {r.missing.map((s) => (
                  <span key={s} className="tag">{s}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function RoleMap({ roles, country }) {
  const [active, setActive] = useState(roles[0]);
  const W = 560;
  const H = 380;
  const pad = 34;
  const px = (x) => pad + x * (W - pad * 2);
  const py = (y) => pad + (1 - y) * (H - pad * 2);

  return (
    <Panel title="Role similarity map" note="closer means more shared skills">
      <div className="map-wrap">
        <svg viewBox={`0 0 ${W} ${H}`} className="map" role="group" aria-label="Map of roles by skill similarity">
          {roles.map((r) => (
            <circle
              key={r.name}
              cx={px(r.x)}
              cy={py(r.y)}
              r={active.name === r.name ? 12 : 8 + Math.min(r.job_count / 60, 4)}
              fill={CLUSTER_COLORS[r.cluster % CLUSTER_COLORS.length]}
              stroke="#1F1B2E"
              strokeWidth={active.name === r.name ? 3 : 1.5}
              tabIndex={0}
              aria-label={r.name}
              onMouseEnter={() => setActive(r)}
              onFocus={() => setActive(r)}
              style={{ cursor: "pointer" }}
            />
          ))}
        </svg>
        <div className="map-read">
          <div className="label">Selected role</div>
          <h3>{active.name}</h3>
          <p className="small">
            {active.job_count < 8
              ? `Not enough postings in ${country}.`
              : active.median_salary_lpa == null
              ? "Salary data is not available."
              : `Typical pay ${active.median_salary_lpa} LPA.`}{" "}
            {active.job_count} postings.
          </p>
          <div className="label" style={{ margin: "12px 0 8px" }}>Most common skills</div>
          <div className="chips">
            {active.top_skills.map((s) => (
              <span key={s.name} className="tag">{s.name} {Math.round(s.share_pct)}%</span>
            ))}
          </div>
          <p className="muted small" style={{ marginTop: 14 }}>
            Hover or tab to a dot. Dots of the same color belong to the same skill group, which makes
            switching between them easier.
          </p>
        </div>
      </div>
    </Panel>
  );
}

export default function Careers() {
  const state = useJson("careers");
  const { country } = useCountry();
  const selectedCountry = country || state.data?.country || "";

  return (
    <>
      <PageHeader eyebrow="Careers">
        Where your skills can <span className="hl">take</span> you
      </PageHeader>
      {state.data && (
        <CountryNotice
          country={country}
          dataCountry={state.data.country}
          note={state.data.note}
        />
      )}
      <DataState {...state}>
        {(d) => (
          <>
            <Matcher
              key={`${d.source}-${d.fetched_at}-${d.country}`}
              data={d}
              country={selectedCountry}
            />
            <div className="gap-top">
              {d.roles.length
                ? <RoleMap
                    key={`${d.source}-${d.fetched_at}-${d.country}`}
                    roles={d.roles}
                    country={selectedCountry}
                  />
                : <Panel title="Role similarity map"><p className="muted">Role data is not available for this source.</p></Panel>}
            </div>
            <p className="muted small">Core skills appear in at least a quarter of a role's postings.</p>
            <DataSources
              source={d.source}
              fetchedAt={d.fetched_at}
              fallback={d.fallback}
              country={d.country}
            />
          </>
        )}
      </DataState>
    </>
  );
}
