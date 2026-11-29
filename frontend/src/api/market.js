// Later: swap this URL for your FastAPI endpoint (same JSON shape).
export async function getMarket() {
  const res = await fetch("/data/market.json");
  if (!res.ok) throw new Error("Could not load market data");
  return res.json();
}