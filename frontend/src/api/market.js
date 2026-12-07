import { getApiUrl } from "./client";

export async function getMarket() {
  const res = await fetch(getApiUrl("market"));
  if (!res.ok) throw new Error("Could not load market data");
  return res.json();
}