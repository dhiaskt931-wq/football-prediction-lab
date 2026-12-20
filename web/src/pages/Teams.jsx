import { useSearchParams } from "react-router-dom";
import { num, signed } from "../format.js";
import { useApi } from "../useApi.js";
import LineCard from "../components/LineCard.jsx";
import Status from "../components/Status.jsx";

const BLUE = "#257de0";
const ORANGE = "#f47230";

function TeamCharts({ slug }) {
  const state = useApi(`/api/teams/${slug}/ratings`);
  const t = state.data;
  if (!t) return <Status state={state} />;
  return (
    <div className="two-col">
      <div className="card">
        <h2>Elo rating</h2>
        <p className="muted small">From results only. A win against a strong team gains more points. Start: 1500.</p>
        <LineCard data={t.history} lines={[{ key: "elo", name: "Elo", color: BLUE }]} />
      </div>
      <div className="card">
        <h2>Attack and defence (xG)</h2>
        <p className="muted small">
          % better than an average Bundesliga team. Attack: more xG created. Defence: less xG allowed. Up is good for both.
        </p>
        <LineCard data={t.history} unit="%" reference={0} referenceLabel="league average"
          lines={[{ key: "attack_pct", name: "Attack", color: BLUE }, { key: "defence_pct", name: "Defence", color: ORANGE }]} />
      </div>
    </div>
  );
}

function RatingsTable({ teams, selected, onSelect }) {
  const rows = [...teams].sort((a, b) => b.rating.elo - a.rating.elo);
  return (
    <div className="card table-card">
      <h2>All teams now</h2>
      <table className="data">
        <thead>
          <tr>
            <th>Team</th><th className="num">Elo</th><th className="num">Attack</th><th className="num">Defence</th>
            <th className="num" title="xG difference per match, whole season">xG diff (season)</th>
            <th className="num" title="xG difference per match, last 5 matches">xG diff (last 5)</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => (
            <tr key={t.slug} className={t.slug === selected ? "selected" : ""} onClick={() => onSelect(t.slug)}>
              <td><button type="button" className="link" onClick={() => onSelect(t.slug)}>{t.team}</button></td>
              <td className="num">{num(t.rating.elo, 0)}</td>
              <td className="num">{signed(t.rating.attack_pct, 0)}% <span className="rank">#{t.rating.attack_rank}</span></td>
              <td className="num">{signed(t.rating.defence_pct, 0)}% <span className="rank">#{t.rating.defence_rank}</span></td>
              <td className="num">{signed(t.form.season_xg_diff, 2)}</td>
              <td className="num">{signed(t.form.last_5_xg_diff, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LuckTable() {
  const state = useApi("/api/luck");
  if (!state.data) return <Status state={state} />;
  const rows = state.data.teams;
  const edge = Math.max(...rows.map((r) => Math.abs(r.points_minus_xpoints)));
  return (
    <div className="card table-card">
      <h2>Points vs chances: who was lucky, who was unlucky?</h2>
      <p className="muted small">
        Expected points come from both teams' xG in every match. More points than expected (blue) often means good
        finishing or luck; fewer (orange) the opposite. Over a season this usually evens out.
      </p>
      <table className="data">
        <thead>
          <tr>
            <th>Team</th><th className="num">Points</th><th className="num">Expected</th>
            <th className="num">Difference</th><th className="bar-col" aria-hidden="true" /><th className="num">Goals / xG</th><th className="num">Conceded / xG against</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const d = r.points_minus_xpoints;
            const width = `${(50 * Math.abs(d)) / edge}%`;
            return (
              <tr key={r.slug}>
                <td>{r.team}</td>
                <td className="num">{r.points}</td>
                <td className="num">{num(r.xpoints, 1)}</td>
                <td className="num">{signed(d, 1)}</td>
                <td className="bar-col" aria-hidden="true">
                  <div className="diverge">
                    <div className={`bar ${d >= 0 ? "up" : "down"}`} style={d >= 0 ? { left: "50%", width } : { right: "50%", width }} />
                  </div>
                </td>
                <td className="num">{r.goals} / {num(r.xg, 1)}</td>
                <td className="num">{r.conceded} / {num(r.xg_against, 1)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function Teams() {
  const state = useApi("/api/teams");
  const [params, setParams] = useSearchParams();
  const teams = state.data?.teams ?? [];
  const best = [...teams].sort((a, b) => b.rating.elo - a.rating.elo)[0];
  const selected = params.get("team") ?? best?.slug;
  const select = (slug) => setParams({ team: slug }, { replace: true });
  const current = teams.find((t) => t.slug === selected);

  return (
    <section>
      <h1>Team ratings</h1>
      <p className="lead">
        Two ways to rate a team: Elo looks only at results, the xG ratings look at the chances a team creates and
        allows, with recent matches counting more. Pick a team to see how both moved this season.
      </p>
      <Status state={state} />
      {teams.length > 0 && (
        <>
          <div className="picker">
            <label htmlFor="team">Team</label>
            <select id="team" value={selected} onChange={(e) => select(e.target.value)}>
              {[...teams].sort((a, b) => a.team.localeCompare(b.team)).map((t) => (
                <option key={t.slug} value={t.slug}>{t.team}</option>
              ))}
            </select>
            {current && (
              <span className="muted small">
                Elo #{current.rating.elo_rank} · attack #{current.rating.attack_rank} · defence #{current.rating.defence_rank}
              </span>
            )}
          </div>
          {selected && <TeamCharts slug={selected} />}
          <RatingsTable teams={teams} selected={selected} onSelect={select} />
          <LuckTable />
        </>
      )}
    </section>
  );
}
