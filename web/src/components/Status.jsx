// Loading and error messages for a page.
export default function Status({ state }) {
  if (state.waking) return <p className="muted">Waking up the server, this can take up to a minute…</p>;
  if (state.loading && !state.data) return <p className="muted">Loading…</p>;
  if (state.error) return <div className="card error-text">Could not load the data: {state.error.message}</div>;
  return null;
}
