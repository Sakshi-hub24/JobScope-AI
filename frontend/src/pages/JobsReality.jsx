import { useState } from "react";
import useJson from "../hooks/useJson";
import DataState from "../components/DataState";
import PageHeader from "../components/PageHeader";
import Panel from "../components/Panel";
import BarList from "../components/BarList";

const lpa = (v) => `${v} L`;
const MAX_LPA = 80;

function Estimator({ est }) {
  const [title, setTitle] = useState(est.titles[0]);
  const [level, setLevel] = useState(est.levels[1]);

  const cell = est.table[`${title}|${level}`];
  const enough = cell && cell.count >= 8;
  const r = enough ? cell : est.level_fallback[level];
  const pos = (v) => `${Math.min((v / MAX_LPA) * 100, 100)}%`;

  return (
    <Panel title="What could this role pay?" note="salary estimator">
      <div className="est">
        <div className="stack">
          <div className="field">
            <label htmlFor="est-title">Role</label>
            <select id="est-title" value={title} onChange={(e) => setTitle(e.target.value)}>
              {est.titles.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="est-level">Experience</label>
            <select id="est-level" value={level} onChange={(e) => setLevel(e.target.value)}>
              {est.levels.map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="est-result">
          <div className="label">Typical pay</div>
          <div className="est-number">{r.median} LPA</div>
          <p className="small">
            Half of similar postings pay between {r.low} and {r.high} LPA.
          </p>
          <div
            className="range"
            role="img"
            aria-label={`Pay range ${r.low} to ${r.high} LPA, typical ${r.median} LPA`}
          >
            <span className="range-fill" style={{ left: pos(r.low), width: `calc(${pos(r.high)} - ${pos(r.low)})` }} />
            <span className="range-mark" style={{ left: pos(r.median) }} />
          </div>
          <p className="muted small">
            {enough
              ? `Based on ${cell.count} postings for this role and level.`
              : "Too few postings for this exact role, so this shows all roles at this level."}
          </p>
        </div>
      </div>
    </Panel>
  );
}

export default function JobsReality() {
  const state = useJson("jobs_reality");

  return (
    <>
      <PageHeader eyebrow="Jobs reality">
        Pay, competition and the <span className="hl">truth</span> about entry level
      </PageHeader>

      <DataState {...state}>
        {(d) => {
          const positive = d.skill_premium.filter((s) => s.premium_pct > 0);
          return (
            <>
              <Estimator est={d.estimator} />

              <div className="grid-3 gap-top">
                <Panel title="Pay by experience" note="median, LPA">
                  <BarList items={d.experience} valueKey="median_salary_lpa" format={lpa} />
                </Panel>
                <Panel title="Pay by city" note="top 8, median LPA">
                  <BarList items={d.cities.slice(0, 8)} valueKey="median_salary_lpa" format={lpa} />
                </Panel>
                <Panel title="Top paying roles" note="median, LPA">
                  <BarList items={d.roles} valueKey="median_salary_lpa" format={lpa} />
                </Panel>
              </div>

              <div className="grid-main">
                <Panel title="Can freshers get in?" note="postings for 0-1 year">
                  <p className="lead">
                    <b>{d.fresher.share_pct}%</b> of postings are for freshers, with a typical pay of{" "}
                    <b>{d.fresher.median_salary_lpa} LPA</b>.
                  </p>
                  <div className="label" style={{ margin: "14px 0 10px" }}>Roles with the most fresher postings</div>
                  <BarList items={d.fresher.roles} valueKey="fresher_pct" format={(v) => `${v}%`} />
                  <div className="label" style={{ margin: "14px 0 8px" }}>Skills fresher postings ask for</div>
                  <div className="chips">
                    {d.fresher.skills.map((s) => (
                      <span key={s.name} className="tag">{s.name}</span>
                    ))}
                  </div>
                </Panel>
                <Panel title="Does education change pay?" note="median, LPA">
                  <BarList items={d.education} valueKey="median_salary_lpa" format={lpa} />
                </Panel>
              </div>

              <div className="grid-2">
                <Panel title="Do skills change your pay?" note="vs same role and level">
                  <BarList items={positive} valueKey="premium_pct" format={(v) => `+${v}%`} />
                  <p className="muted small">
                    Compared with other postings of the same role and experience level. The gaps are
                    small in this dataset, so role and experience matter far more than any one skill.
                  </p>
                </Panel>
                <Panel title="Where is the competition?" note="applicants per opening">
                  <BarList items={d.competition.by_role} valueKey="ratio" />
                  <p className="muted small">
                    Dataset-provided applicant and opening counts. Company types look similar:{" "}
                    {d.competition.by_company_type.map((c) => `${c.name} ${c.ratio}`).join(", ")}.
                  </p>
                </Panel>
              </div>

              <p className="muted small">{d.meta.note}</p>
            </>
          );
        }}
      </DataState>
    </>
  );
}
