// All calls to the FastAPI backend go through here.
// Development: empty base URL, Vite forwards /api to localhost:8000.
// Hosted: set VITE_API_URL (e.g. https://my-api.onrender.com) when building.
const BASE = import.meta.env.VITE_API_URL ?? "";
export const SCHEMA_VERSION = 2; // the export schema this app understands

async function request(path, options = {}) {
  const response = await fetch(BASE + path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : response.statusText;
    throw new Error(`${response.status}: ${detail}`);
  }
  return response.json();
}

export const getJson = (path, signal) => request(path, { signal });

export const postJson = (path, body, signal) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
