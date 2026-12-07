function formatDate(value) {
  if (!value) return null;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(date);
}

export default function DataSources({
  source,
  fetchedAt,
  fallback,
  dateFrom,
  dateTo,
  country,
}) {
  const countryText = country ? ` Country: ${country}.` : "";

  if (source === "yubhub") {
    const fetched = formatDate(fetchedAt);
    return (
      <p className="muted small">
        Data sources:{" "}
        <a href="https://yubhub.co" target="_blank" rel="noreferrer">
          YubHub
        </a>
        {" "}(live job listings{fetched ? `, fetched ${fetched}` : ""}), with the Kaggle dataset
        {" "}India Tech Jobs 2024-2026 | Salary &amp; Skills as a fallback.{" "}
        Salary and skills are AI-extracted by YubHub and may be missing.{countryText}
      </p>
    );
  }

  const from = formatDate(dateFrom);
  const to = formatDate(dateTo);
  const posted = from && to ? ` Posted ${from} to ${to}.` : "";

  if (fallback) {
    return (
      <p className="muted small">
        Showing the Kaggle dataset India Tech Jobs 2024-2026 | Salary &amp; Skills
        {" "}because live YubHub data is unavailable. Dataset appears to be synthetic
        or sample data; shown for demonstration.{posted}{countryText}
      </p>
    );
  }

  return (
    <p className="muted small">
      Data sources: Kaggle dataset India Tech Jobs 2024-2026 | Salary &amp; Skills.
      {" "}Dataset appears to be synthetic or sample data; shown for demonstration.{posted}{countryText}
    </p>
  );
}
