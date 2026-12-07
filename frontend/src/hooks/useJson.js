import { useEffect, useState } from "react";
import { getApiUrl } from "../api/client";
import useCountry from "./useCountry";

export default function useJson(name) {
  const { country, setDefaultCountry } = useCountry();
  const requestKey = `${name}:${country || "default"}`;
  const [result, setResult] = useState({ key: null, data: null, error: false });

  useEffect(() => {
    const controller = new AbortController();

    fetch(getApiUrl(name, country), { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw new Error("bad response");
        return r.json();
      })
      .then((data) => {
        if (!country) {
          setDefaultCountry(data.country);
        }
        setResult({ key: requestKey, data, error: false });
      })
      .catch((error) => {
        if (error.name !== "AbortError") {
          setResult((previous) => ({
            key: requestKey,
            data: previous.data,
            error: true,
          }));
        }
      });
    return () => {
      controller.abort();
    };
  }, [country, name, requestKey, setDefaultCountry]);

  return {
    data: result.data,
    error: result.key === requestKey && result.error,
    loading: result.key !== requestKey,
  };
}
