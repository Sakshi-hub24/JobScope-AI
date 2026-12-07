import { useState } from "react";
import useJson from "../hooks/useJson";
import DataState from "../components/DataState";
import PageHeader from "../components/PageHeader";
import Panel from "../components/Panel";
import BarList from "../components/BarList";
import DataSources from "../components/DataSources";

const lpa = (v) => (v == null ? "—" : `${v} L`);
const MAX_LPA = 80;

function Estimator({ est, country, activeSource, estimatorSource }) {
  const [title, setTitle] = useState(est.titles[0] || "");
  const [level, setLevel] = useState(est.levels[1] || est.levels[0] || "");
  const sourceNote =
    estimatorSource === activeSource
      ? "Salary estimates use the Kaggle dataset."
      : `Salary estimates use the Kaggle dataset; other statistics use ${activeSource === "yubhub" ? "YubHub" : "the active source"}.`;

  const cell = est.table[`${title}|${level}`];
  const enough = cell && cell.count >= 8;
  const r = enough ? cell : est.level_fallback[level];
  if (!r) {
    return (
      <Panel title="What could this role pay?" note="Kaggle dataset">
        <p className="muted">
          Salary data is not available in the Kaggle dataset for {country}.
        </p>
        <p className="muted small">{sourceNote}</p>
      </Panel>
    );
  }
  const pos = (v) => `${Math.min((v / MAX_LPA) * 100, 100)}%`;

  return (
    <Panel title="What could this role pay?" note="Kaggle dataset">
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
          <p className="muted small">{sourceNote}</p>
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
          return (
            <>
              <p className="muted small">
                Salary medians and estimates use Kaggle data for{" "}
                {d.country === "all" ? "all countries" : d.country}.
              </p>
              <Estimator
                key={`${d.source}-${d.fetched_at}-${d.country}`}
                est={d.estimator}
                country={d.country}
                activeSource={d.source}
                estimatorSource={d.estimator_source}
              />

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

              <DataSources
                source={d.source}
                fetchedAt={d.fetched_at}
                fallback={d.fallback}
                country={d.country}
              />
            </>
          );
        }}
      </DataState>
    </>
  );
}
