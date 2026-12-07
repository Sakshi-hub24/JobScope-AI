import { describe, expect, it } from "vitest";
import { getApiUrl } from "./client";

describe("getApiUrl", () => {
  it("maps the jobs-reality data name to the backend route", () => {
    const url = new URL(getApiUrl("jobs_reality"));

    expect(url.pathname).toBe("/api/jobs-reality");
    expect(url.search).toBe("");
  });

  it("leaves source selection to the backend when none is requested", () => {
    const url = new URL(getApiUrl("market"));

    expect(url.pathname).toBe("/api/market");
    expect(url.search).toBe("");
  });

  it("adds the selected country to the API request", () => {
    const url = new URL(getApiUrl("jobs_reality", "United States"));

    expect(url.pathname).toBe("/api/jobs-reality");
    expect(url.searchParams.get("country")).toBe("United States");
  });

  it("rejects names without a configured backend route", () => {
    expect(() => getApiUrl("unknown")).toThrow("Unknown API endpoint");
  });
});
