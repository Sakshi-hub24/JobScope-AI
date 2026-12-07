import { useCallback } from "react";
import { useSearchParams } from "react-router-dom";

export default function useCountry() {
  const [searchParams, setSearchParams] = useSearchParams();
  const country = searchParams.get("country") || null;

  const setCountry = useCallback(
    (value) => {
      const next = new URLSearchParams(searchParams);
      if (value) {
        next.set("country", value);
      } else {
        next.delete("country");
      }
      setSearchParams(next);
    },
    [searchParams, setSearchParams],
  );

  const setDefaultCountry = useCallback(
    (value) => {
      if (!value) return;
      setSearchParams(
        (current) => {
          if (current.get("country")) return current;
          const next = new URLSearchParams(current);
          next.set("country", value);
          return next;
        },
        { replace: true },
      );
    },
    [setSearchParams],
  );

  return { country, setCountry, setDefaultCountry };
}
