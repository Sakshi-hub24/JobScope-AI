export default function StatTile({ label, value, color }) {
  return (
    <div className="box stat">
      <div className="label">
        <i className="dot" style={{ background: color }} />
        {label}
      </div>
      <div className="stat-value">{value}</div>
    </div>
  );
}
