export default function PageHeader({ eyebrow, children }) {
  return (
    <div className="page-header">
      <div className="label">{eyebrow}</div>
      <h1 className="page-title">{children}</h1>
    </div>
  );
}
