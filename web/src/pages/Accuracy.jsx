import { useState } from "react";
import { num, pct } from "../format.js";
import { useApi } from "../useApi.js";
import LineCard from "../components/LineCard.jsx";
import Status from "../components/Status.jsx";

const BLUE = "#257de0";
const ORANGE = "#f47230";
const GREY = "#8a8f98";
const MARKETS = { "1x2": "Home / draw / away", ou: "3+ goals or not", btts: "Both teams score" };
const PARTS = { all: "All matches", understat_archive: "xG from Understat", football_data_scaled: "xG from football-data (scaled)" };

// "model_better_by" = rival's log loss minus mine, with a luck range (low, high)
function verdict(row) {
  if (row.low > 0) return { text: "my model clearly better", cls: "good" };
  if (row.high < 0) return { text: `${row.rival} clearly better`, cls: "bad" };
  return { text: "difference within the luck range", cls: "even" };
}

function MarketCard({ market, rows }) {
  const mine = rows[0].model;
  return (
    <div className="card market">
      <h2>{MARKETS[market]}</h2>
      <div className="market-loss"><strong>{num(mine, 3)}</strong> <span className="muted">my log loss</span></div>
      {rows.map((r) => {
        const v = verdict(r);
        return (
          <div key={r.rival} className="rival">
            <div>
              vs {r.rival === "bookmakers" ? "bookmakers (benchmark)" : r.rival}: <strong>{num(r.rival_loss, 3)}</strong>
            </div>
            <div className={`verdict ${v.cls}`}>{v.text}</div>
          </div>
        );
      })}
    </div>
  );
}

function GoalsTiles({ goals }) {
  return (
    <div className="tiles">
      {Object.entries(goals).map(([part, g]) => (
        <div key={part} className="card tile">
          <div className="label">{PARTS[part] ?? part}</div>
          <div className="tile-big">× {num(g.ratio, 2)}</div>
          <div className="muted small">
            predicted {num(g.predicted_per_match, 2)} vs real {num(g.real_per_match, 2)} goals per match · {g.matches} matches
          </div>
          <div className="muted small">luck range × {num(g.ratio_low, 2)} to {num(g.ratio_high, 2)}</div>
        </div>
      ))}
    </div>
  );
}

const outcome = (m) => (m.home_goals > m.away_goals ? "home" : m.home_goals < m.away_goals ? "away" : "draw");

function MatchesTable({ matches }) {
  const days = [...new Set(matches.map((m) => m.matchday))].sort((a, b) => a - b);
  const [day, setDay] = useState(days[days.length - 1]);
  const rows = matches.filter((m) => m.matchday === day);
  return (
    <div className="card table-card">
      <div className="row-between">
        <h2>Match by match</h2>
        <label className="picker-inline">
          Matchday{" "}
          <select value={day} onChange={(e) => setDay(Number(e.target.value))}>
            {days.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
      </div>
      <p className="muted small">The chance given to what really happened is in bold. Higher is better.</p>
      <table className="data">
        <thead>
          <tr>
            <th>Match</th><th className="num">Result</th>
            <th className="num">Mine: home / draw / away</th><th className="num">Bookmakers: home / draw / away</th>
            <th className="num">Goals predicted</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((m) => {
            const result = outcome(m);
            const cell = (p, key) => (key === result ? <strong>{pct(p)}</strong> : <span className="muted">{pct(p)}</span>);
            return (
              <tr key={`${m.home_team}-${m.away_team}`}>
                <td>{m.home_team} – {m.away_team}</td>
                <td className="num">{m.home_goals}–{m.away_goals}</td>
                <td className="num">{cell(m.p_home, "home")} / {cell(m.p_draw, "draw")} / {cell(m.p_away, "away")}</td>
                <td className="num">
                  {m.book_home == null ? "–" : <>{cell(m.book_home, "home")} / {cell(m.book_draw, "draw")} / {cell(m.book_away, "away")}</>}
                </td>
                <td className="num">{num(m.predicted_goals, 1)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function Accuracy() {
  const state = useApi("/api/accuracy");
  const a = state.data;
  if (!a) return (<section><h1>Accuracy</h1><Status state={state} /></section>);
  const s = a.season;
  const byMarket = Object.keys(MARKETS).map((m) => [m, s.markets.filter((r) => r.market === m)]);
  const reconstructed = s.kinds.reconstructed ?? 0;

  return (
    <section>
      <h1>Accuracy</h1>
      <p className="lead">
        How good were the forecasts this season? {s.matches} matches graded. Log loss measures how much probability
        the forecast gave to what really happened: lower is better. The bookmakers' chances (margin removed) are only a
        benchmark for how close the model gets.
      </p>
      {reconstructed > 0 && (
        <div className="note">
          {reconstructed} of {s.matches} forecasts are reconstructed: made afterwards, but strictly with the data known
          before each match (walk-forward). Live forecasts saved before kick-off replace them from now on.
        </div>
      )}

      <div className="tiles three">
        {byMarket.filter(([, rows]) => rows.length).map(([m, rows]) => <MarketCard key={m} market={m} rows={rows} />)}
      </div>

      <div className="card">
        <h2>Good weeks and bad weeks</h2>
        <p className="muted small">Home / draw / away log loss per matchday. Lower is better; single matchdays are noisy.</p>
        <LineCard data={a.matchdays} xKey="matchday" xFormat={(d) => `MD ${d}`} digits={3}
          lines={[{ key: "model_1x2", name: "My model", color: BLUE }, { key: "book_1x2", name: "Bookmakers (benchmark)", color: GREY }]} />
      </div>

      <h2 className="section-title">Goals: predicted vs real</h2>
      <p className="muted small">
        Predicted goals divided by real goals. × 1.00 is perfect; above 1 the model expected too many goals. Shown per
        xG source, because this season's xG comes from two sources.
      </p>
      <GoalsTiles goals={s.goals} />

      <div className="two-col">
        <div className="card">
          <h2>Goals per match, per matchday</h2>
          <LineCard data={a.matchdays} xKey="matchday" xFormat={(d) => `MD ${d}`} digits={2}
            lines={[{ key: "predicted_goals", name: "Predicted", color: BLUE }, { key: "real_goals", name: "Real", color: ORANGE }]} />
        </div>
        <div className="card">
          <h2>football-data xG factor</h2>
          <p className="muted small">
            football-data's xG is scaled to Understat's level. The factor mixes two estimates and is recalculated each
            matchday from earlier matches only.
          </p>
          <LineCard data={a.xg_calibration_factor} xKey="matchday" xFormat={(d) => `MD ${d}`} digits={3} reference={1} referenceLabel="no scaling" referencePosition="insideBottomLeft"
            lines={[{ key: "factor", name: "Used factor", color: BLUE }, { key: "paired", name: "From shared matches", color: GREY },
                    { key: "goals_based", name: "From goals", color: ORANGE }]} />
        </div>
      </div>

      <MatchesTable matches={a.matches} />
    </section>
  );
}
