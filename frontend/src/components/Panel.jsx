export default function Panel({ title, note, children, className = "" }) {
  return (
    <section className={`box panel ${className}`}>
      <div className="panel-head">
        <h2>{title}</h2>
        {note && <span className="label">{note}</span>}
      </div>
      {children}
    </section>
  );
}
