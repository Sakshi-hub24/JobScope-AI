// Shows loading / error text, or calls children(data) when the data is ready.
export default function DataState({ data, error, children }) {
  if (error) {
    return <p className="error">Could not load data. Check that the files are in public/data.</p>;
  }
  if (!data) return <p className="muted">Loading...</p>;
  return children(data);
}
