const API_ENDPOINTS = {
  market: "market",
  jobs_reality: "jobs-reality",
  careers: "careers",
};

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export function getApiUrl(name, country) {
  const endpoint = API_ENDPOINTS[name];
  if (!endpoint) {
    throw new Error(`Unknown API endpoint: ${name}`);
  }

  const url = new URL(`/api/${endpoint}`, API_BASE_URL);
  if (country) {
    url.searchParams.set("country", country);
  }
  return url.toString();
}
