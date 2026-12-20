import { pct } from "../format.js";

// Home win / draw / away win as one bar that adds up to 100%.
export default function ChanceBar({ home, draw, away }) {
  const parts = [
    { key: "home", value: home, label: "Home win" },
    { key: "draw", value: draw, label: "Draw" },
    { key: "away", value: away, label: "Away win" },
  ];
  return (
    <div className="chance">
      <div className="chance-bar" role="img" aria-label={parts.map((p) => `${p.label} ${pct(p.value)}`).join(", ")}>
        {parts.map((p) => (
          <div key={p.key} className={`seg ${p.key}`} style={{ flexGrow: p.value }} title={`${p.label}: ${pct(p.value, 1)}`} />
        ))}
      </div>
      <div className="chance-labels">
        {parts.map((p) => (
          <span key={p.key}>
            <i className={`dot ${p.key}`} /> {p.label} <strong>{pct(p.value)}</strong>
          </span>
        ))}
      </div>
    </div>
  );
}
