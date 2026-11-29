import { useEffect, useState } from "react";

const cache = {};

// Loads /data/<name>.json once and remembers it.
// Later you can point this at your FastAPI backend instead.
export default function useJson(name) {
  const [state, setState] = useState({ data: cache[name] || null, error: false });

  useEffect(() => {
    if (cache[name]) return;
    let cancelled = false;
    fetch(`/data/${name}.json`)
      .then((r) => {
        if (!r.ok) throw new Error("bad response");
        return r.json();
      })
      .then((data) => {
        cache[name] = data;
        if (!cancelled) setState({ data, error: false });
      })
      .catch(() => {
        if (!cancelled) setState({ data: null, error: true });
      });
    return () => {
      cancelled = true;
    };
  }, [name]);

  return state;
}
