export default function CountrySelect({ countries, country, onChange }) {
  return (
    <div className="field">
      <label htmlFor="country-select">Country</label>
      <select
        id="country-select"
        value={country}
        onChange={(event) => onChange(event.target.value)}
      >
        {countries.map((item) => (
          <option key={item.name} value={item.name}>
            {item.name} ({item.job_count})
          </option>
        ))}
        <option value="all">All countries</option>
      </select>
    </div>
  );
}
