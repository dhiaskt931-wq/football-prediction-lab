import { date, num, pct } from "../format.js";
import { useApi } from "../useApi.js";
import ChanceBar from "../components/ChanceBar.jsx";
import ScoreGrid from "../components/ScoreGrid.jsx";
import Status from "../components/Status.jsx";

function MatchCard({ m }) {
  return (
    <article className="card match">
      <header className="match-head">
        <div className="team home">{m.home_team}</div>
        <div className="xg-pair">
          <span>{num(m.expected_goals.home, 1)}</span>
          <small>expected goals</small>
          <span>{num(m.expected_goals.away, 1)}</span>
        </div>
        <div className="team away">{m.away_team}</div>
      </header>
      <ChanceBar home={m.chances.home_win} draw={m.chances.draw} away={m.chances.away_win} />

      <div className="match-body">
        <ScoreGrid grid={m.score_grid} home={m.home_team} away={m.away_team} />
        <div className="match-side">
          <div className="mini-stats">
            <div><strong>{pct(m.chances.over_2_5)}</strong><span>3+ goals</span></div>
            <div><strong>{pct(m.chances.both_teams_score)}</strong><span>both teams score</span></div>
          </div>
          <div className="muted small">
            Most likely scores: {m.likely_scores.map((s) => `${s.score} (${pct(s.chance)})`).join(", ")}
          </div>
          {m.why.length > 0 && (
            <ul className="why">
              {m.why.map((w) => <li key={w}>{w}</li>)}
            </ul>
          )}
        </div>
      </div>
    </article>
  );
}

export default function Forecasts() {
  const state = useApi("/api/forecasts");
  const f = state.data;
  return (
    <section>
      <h1>Matchday forecasts</h1>
      <Status state={state} />
      {f && (
        <>
          <p className="lead">
            Matchday {f.matchday} of the Bundesliga {f.season}, planned for {date(f.matches[0]?.planned_date)}. Made on{" "}
            {date(f.made_on)} with results until {date(f.data_until)}. Expected goals come from each team's recent xG
            for and against; the chances come from a Dixon-Coles model.
          </p>
          {f.matches.length === 0 && <p className="muted">No upcoming matches.</p>}
          <div className="match-list">
            {f.matches.map((m) => <MatchCard key={`${m.home_team}-${m.away_team}`} m={m} />)}
          </div>
        </>
      )}
    </section>
  );
}
