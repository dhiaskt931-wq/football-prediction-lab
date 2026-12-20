import { useEffect, useState } from "react";
import { getJson } from "./api.js";

// Free hosting (Render) puts the API to sleep after ~15 minutes without visitors.
// Waking up takes up to a minute: until then requests fail ("Failed to fetch")
// or get 502/503. So we try again a few times before showing an error.
const RETRY_DELAYS = [2, 4, 6, 8, 10, 15, 20, 25]; // seconds, about 90 s in total

const isWakingUp = (error) => error instanceof TypeError || /^50[234]:/.test(error.message);
const wait = (seconds, signal) =>
  new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, seconds * 1000);
    signal.addEventListener("abort", () => { clearTimeout(timer); reject(new DOMException("aborted", "AbortError")); });
  });

// Load one GET endpoint: { data, error, loading, waking }. Cancels if the page changes.
export function useApi(path) {
  const [state, setState] = useState({ data: null, error: null, loading: true, waking: false });
  useEffect(() => {
    const controller = new AbortController();
    setState((s) => ({ ...s, loading: true }));

    async function load() {
      for (let attempt = 0; ; attempt++) {
        try {
          const data = await getJson(path, controller.signal);
          setState({ data, error: null, loading: false, waking: false });
          return;
        } catch (error) {
          if (error.name === "AbortError") return;
          if (!isWakingUp(error) || attempt >= RETRY_DELAYS.length) {
            setState({ data: null, error, loading: false, waking: false });
            return;
          }
          setState((s) => ({ ...s, waking: true }));
          await wait(RETRY_DELAYS[attempt], controller.signal);
        }
      }
    }
    load().catch(() => {}); // only an abort can end up here
    return () => controller.abort();
  }, [path]);
  return state;
}
