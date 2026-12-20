import { useEffect, useState } from "react";
import { postJson } from "../api.js";
import { pct } from "../format.js";
import { useApi } from "../useApi.js";
import Pitch from "../components/Pitch.jsx";
import ShapChart from "../components/ShapChart.jsx";

const START = { x: 108, y: 40, body: "Foot", technique: "Normal", situation: "open play", assist: "none",
  first_time: false, under_pressure: false, penalty: false };

export default function XgCalculator() {
  const options = useApi("/api/xg/options");
  const [shot, setShot] = useState(START);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  // ask the API whenever the shot changes (wait 120 ms, cancel older requests)
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => {
      postJson("/api/xg", shot, controller.signal)
        .then((r) => { setResult(r); setError(null); })
        .catch((e) => e.name !== "AbortError" && setError(e.message));
    }, 120);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [shot]);

  const set = (key) => (event) => {
    const value = event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setShot((s) => ({ ...s, [key]: value }));
  };
  const categories = options.data?.categories;

  return (
    <section>
      <h1>xG calculator</h1>
      <p className="lead">
        Click on the pitch to place a shot. The xG is the chance that a shot like this becomes a goal, learned from
        {options.data ? ` ${options.data.trained_on}` : " past shots"}.
      </p>

      <div className="calc">
        <div className="card">
          <Pitch x={shot.x} y={shot.y} disabled={shot.penalty} onChange={(p) => setShot((s) => ({ ...s, ...p }))} />
          <p className="muted small">
            {(120 - shot.x).toFixed(1)} yd from the goal line ·{" "}
            {shot.y === 40 ? "central" : `${Math.abs(shot.y - 40).toFixed(1)} yd ${shot.y < 40 ? "left" : "right"} of the centre`}{" "}
            · arrow keys move the ball (Shift = 5 yd)
          </p>
        </div>

        <div className="stack">
          <div className="card result">
            <div className="label">Expected goals</div>
            <div className="hero">{result ? pct(result.xg, 1) : "–"}</div>
            {result && result.xg > 0 && (
              <div className="muted">about 1 in {Math.max(1, Math.round(1 / result.xg))} shots like this is a goal</div>
            )}
            {error && <div className="error-text">{error}</div>}
          </div>

          <div className="card form">
            <label className="field">
              <span>Body part</span>
              <div className="segmented">
                {(categories?.body ?? ["Foot", "Head", "Other"]).map((b) => (
                  <button key={b} type="button" className={shot.body === b ? "on" : ""}
                    onClick={() => setShot((s) => ({ ...s, body: b }))}>
                    {b}
                  </button>
                ))}
              </div>
            </label>
            {categories &&
              [["situation", "Situation"], ["assist", "Pass before the shot"], ["technique", "Technique"]].map(([key, text]) => (
                <label key={key} className="field">
                  <span>{text}</span>
                  <select value={shot[key]} onChange={set(key)}>
                    {categories[key].map((c) => <option key={c}>{c}</option>)}
                  </select>
                </label>
              ))}
            <div className="checks">
              <label><input type="checkbox" checked={shot.first_time} onChange={set("first_time")} /> First-time shot</label>
              <label><input type="checkbox" checked={shot.under_pressure} onChange={set("under_pressure")} /> Under pressure</label>
              <label><input type="checkbox" checked={shot.penalty} onChange={set("penalty")} /> Penalty</label>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h2>Why this number?</h2>
        {result?.model === "penalty" ? (
          <p>Every penalty gets the same xG: how often penalties were scored in the training matches.</p>
        ) : result ? (
          <>
            <p className="muted">
              The model starts at {pct(result.start_xg, 1)} (its starting point before it looks at this shot). Each bar
              pushes that up (blue) or down (orange). All pushes together give {pct(result.xg, 1)}. Distance and
              angle tell a similar story, so the model sometimes gives most of the "how close" effect to just one of
              them.
            </p>
            <ShapChart reasons={result.reasons} />
            <p className="muted small">
              Pushes are on the log-odds scale (SHAP values). Hover a bar to see how much it multiplies the ratio of goal to
              no goal. Without player positions this uses the simple model; the keeper and defenders are not known here.
            </p>
          </>
        ) : null}
      </div>
    </section>
  );
}
