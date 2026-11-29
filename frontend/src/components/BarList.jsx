export default function BarList({ items, valueKey = "job_count", suffix = "" }) {
  const max = Math.max(...items.map((i) => i[valueKey]), 1);
  return (
    <div>
      {items.map((it, idx) => (
        <div className="bar-row" key={it.name}>
          <span className="bar-name">{it.name}</span>
          <span className="bar-track">
            <span
              className={"bar-fill" + (idx === 0 ? " top" : "")}
              style={{ width: `${(it[valueKey] / max) * 100}%` }}
            />
          </span>
          <span className="bar-value">{it[valueKey]}{suffix}</span>
        </div>
      ))}
    </div>
  );
}