import useJson from "../hooks/useJson";
import DataState from "../components/DataState";
import PageHeader from "../components/PageHeader";
import StatTile from "../components/StatTile";
import Panel from "../components/Panel";
import BarList from "../components/BarList";
import ResumeGap from "../components/ResumeGap";
import DataSources from "../components/DataSources";
import CountrySelect from "../components/CountrySelect";
import CountryNotice from "../components/CountryNotice";
import useCountry from "../hooks/useCountry";

export default function Market() {
  const state = useJson("market");
  const { country, setCountry } = useCountry();
  const selectedCountry = country || state.data?.country || "";

  return (
    <>
      <PageHeader eyebrow="Market overview">
        What the job market <span className="hl">really</span> wants
      </PageHeader>

      {state.data && (
        <>
          <CountryNotice
            country={country}
            dataCountry={state.data.country}
            note={state.data.note}
          />
          <CountrySelect
            countries={state.data.countries}
            country={selectedCountry}
            onChange={setCountry}
          />
        </>
      )}

      <div className="gap-top">
        <DataState {...state}>
          {(d) => (
            <>
              <div className="grid-4">
                <StatTile label="Postings" value={d.stats.postings.toLocaleString("en-IN")} color="var(--yellow)" />
                <StatTile label="Skills tracked" value={d.stats.skills} color="#7FD1AE" />
                <StatTile label="Cities" value={d.stats.cities} color="#B7A9F0" />
                <StatTile label="Remote share" value={d.stats.remote_share_pct == null ? "—" : `${d.stats.remote_share_pct}%`} color="var(--coral)" />
              </div>

              <div className="grid-main">
                <Panel title="Top skills" note="postings mentioning it">
                  <BarList items={d.top_skills.slice(0, 10)} />
                </Panel>
                <Panel title="Find your skill gap">
                  <ResumeGap skills={d.skills_all} />
                </Panel>
              </div>

              <div className="grid-3">
                <Panel title="Work mode">
                  <BarList items={d.work_mode} />
                </Panel>
                <Panel title="Top cities" note="by postings">
                  <BarList items={d.cities.slice(0, 6)} />
                </Panel>
                <Panel title="Experience mix">
                  <BarList items={d.experience} />
                </Panel>
              </div>

              <DataSources
                source={d.source}
                fetchedAt={d.fetched_at}
                fallback={d.fallback}
                dateFrom={d.stats.date_from}
                dateTo={d.stats.date_to}
                country={d.country}
              />
            </>
          )}
        </DataState>
      </div>
    </>
  );
}
