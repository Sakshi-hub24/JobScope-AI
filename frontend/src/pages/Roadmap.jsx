import PageHeader from "../components/PageHeader";

const ITEMS = [
  { title: "JD Decoder", text: "Separates must-have skills from nice-to-haves, flags red-flag phrases, and estimates the real seniority.", needs: "Full job description text" },
  { title: "Copy-Paste JD Detector", text: "Finds near-identical job descriptions posted by different companies, using text similarity.", needs: "Full job description text" },
  { title: "Requirement Inflation Index", text: "Shows how many entry-level postings ask for several years of experience.", needs: "Full job description text" },
  { title: "Ghost Job Detector", text: "Scores postings that stay open or keep reappearing without real hiring behind them.", needs: "Daily snapshots over several weeks" },
  { title: "Emerging Skill Radar", text: "Spots new tools in job posts before they become mainstream.", needs: "Months of continuous posting data" },
  { title: "Company Hiring Pulse", text: "Tracks hiring speed and repost rate for each company as a health signal.", needs: "Posting history per company" },
  { title: "Smart Alerts", text: "Tells you when demand for a skill in your city jumps.", needs: "Live data and a scheduler" },
];

export default function Roadmap() {
  return (
    <>
      <PageHeader eyebrow="Roadmap">
        What's <span className="hl">next</span> for JobScope AI
      </PageHeader>
      <p className="lead" style={{ maxWidth: 640, marginBottom: 24 }}>
        These features need data this version doesn't have: job description text, or postings collected over
        time. The app is built so they can be added later.
      </p>
      <div className="grid-3">
        {ITEMS.map((i) => (
          <section key={i.title} className="box panel">
            <span className="tag">Future scope</span>
            <h2 style={{ marginTop: 14 }}>{i.title}</h2>
            <p className="small">{i.text}</p>
            <p className="muted small">Needs: {i.needs}</p>
          </section>
        ))}
      </div>
    </>
  );
}
