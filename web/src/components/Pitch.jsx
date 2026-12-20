import { useRef } from "react";

// Half a pitch, goal at the top. The model uses StatsBomb coordinates:
// 120 x 80 yards, attacking towards x = 120, goal centre at (120, 40).
// On screen: left-right = StatsBomb y, top-down = 120 - x.
const toScreen = (x, y) => [y, 120 - x];
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export default function Pitch({ x, y, onChange, disabled }) {
  const svg = useRef(null);
  const [sx, sy] = toScreen(x, y);

  function place(event) {
    if (disabled) return;
    const point = svg.current.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const p = point.matrixTransform(svg.current.getScreenCTM().inverse());
    onChange({ x: round(clamp(120 - p.y, 60, 120)), y: round(clamp(p.x, 0, 80)) });
  }

  function keys(event) {
    const step = event.shiftKey ? 5 : 1;
    const moves = { ArrowUp: [step, 0], ArrowDown: [-step, 0], ArrowLeft: [0, -step], ArrowRight: [0, step] };
    const move = moves[event.key];
    if (!move || disabled) return;
    event.preventDefault();
    onChange({ x: clamp(x + move[0], 60, 120), y: clamp(y + move[1], 0, 80) });
  }

  return (
    <svg
      ref={svg}
      className={`pitch ${disabled ? "disabled" : ""}`}
      viewBox="-4 -6 88 70"
      onClick={place}
      onKeyDown={keys}
      tabIndex={0}
      role="application"
      aria-label={`Pitch. Shot at ${(120 - x).toFixed(0)} yards from the goal line. Click or use the arrow keys to move it.`}
    >
      <rect x="0" y="0" width="80" height="60" className="grass" />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <rect key={i} x="0" y={i * 10} width="80" height="5" className="stripe" />
      ))}
      <g className="lines">
        <rect x="0" y="0" width="80" height="60" />
        <rect x="18" y="0" width="44" height="18" />
        <rect x="30" y="0" width="20" height="6" />
        <path d="M 32 18 A 10 10 0 0 0 48 18" />
        <path d="M 30 60 A 10 10 0 0 1 50 60" />
        <circle cx="40" cy="12" r="0.4" className="spot" />
        <rect x="36" y="-2" width="8" height="2" className="goal" />
      </g>
      {/* the part of the goal the shooter can see: the shot angle */}
      <polygon points={`${sx},${sy} 36,0 44,0`} className="cone" />
      <circle cx={sx} cy={sy} r="1.4" className="ball" />
    </svg>
  );
}

const round = (v) => Math.round(v * 2) / 2;
