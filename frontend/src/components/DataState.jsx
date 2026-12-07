// Shows loading / error text, or calls children(data) when the data is ready.
export default function DataState({ data, error, loading, children }) {
  if (error && !data) {
    return <p className="error">Could not load data. Check that the backend is running.</p>;
  }
  if (!data) return <p className="muted">Loading...</p>;
  return (
    <>
      {loading && <p className="muted small">Updating...</p>}
      {error && (
        <p className="error">
          Could not load data. Check that the backend is running.
        </p>
      )}
      {children(data)}
    </>
  );
}
