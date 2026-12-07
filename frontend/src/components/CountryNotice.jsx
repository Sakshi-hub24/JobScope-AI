export default function CountryNotice({ country, dataCountry, note }) {
  const selectedCountry = country || dataCountry;
  const message =
    selectedCountry === "all"
      ? "Mixes countries, so treat as a rough guide."
      : dataCountry === selectedCountry
        ? note
        : null;

  if (!message) return null;
  return <p className="muted small">{message}</p>;
}
