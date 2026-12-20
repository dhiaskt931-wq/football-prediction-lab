import { pct } from "../format.js";
import { useTheme } from "../theme.jsx";

// Chance of every score: rows = home goals, columns = away goals.
// Darker = more likely (one colour, light to dark).
export default function ScoreGrid({ grid, home, away }) {
  if (!grid) return null;
  const top = Math.max(...grid.flat());
  const { colors: c } = useTheme();
  return (
    <table className="score-grid">
      <caption className="muted small">Chance of each score ({home} goals down, {away} goals across)</caption>
      <thead>
        <tr>
          <th />
          {grid[0].map((_, a) => <th key={a}>{a}</th>)}
        </tr>
      </thead>
      <tbody>
        {grid.map((row, h) => (
          <tr key={h}>
            <th>{h}</th>
            {row.map((p, a) => (
              <td key={a} title={`${h}-${a}: ${pct(p, 1)}`}
                style={{ background: `rgba(${c.heat}, ${(0.08 + 0.85 * p / top).toFixed(3)})`,
                         color: p / top > 0.55 ? "#fff" : "var(--ink)" }}>
                {p >= 0.01 ? Math.round(100 * p) : ""}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
