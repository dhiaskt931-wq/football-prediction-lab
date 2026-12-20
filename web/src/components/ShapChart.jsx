import { useTheme } from "../theme.jsx";
import { Bar, BarChart, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";


function valueText(feature, value) {
  if (feature === "distance") return `${value.toFixed(1)} yd`;
  if (feature === "angle") return `${value.toFixed(0)}°`;
  if (typeof value === "boolean") return value ? "yes" : "no";
  return String(value);
}

function Tip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const r = payload[0].payload;
  return (
    <div className="tooltip">
      <strong>{r.name}</strong>
      <div>
        {r.push >= 0 ? "raises" : "lowers"} the goal : no-goal ratio × {Math.exp(r.push).toFixed(2)}
      </div>
      <div className="muted">push {r.push >= 0 ? "+" : ""}{r.push.toFixed(2)} (log-odds)</div>
    </div>
  );
}

// One bar per feature: how far it pushes this shot's xG up or down
// compared with the model's starting point (SHAP values).
export default function ShapChart({ reasons }) {
  const { colors: c } = useTheme(); // blue raises the xG, orange lowers it
  const rows = reasons.map((r) => ({ name: `${r.label}: ${valueText(r.feature, r.value)}`, push: r.push }));
  // symmetric axis, rounded up to 0.25, so 0 is always in the middle
  const edge = Math.ceil(Math.max(0.5, ...rows.map((r) => Math.abs(r.push))) * 4) / 4;
  const ticks = [-edge, -edge / 2, 0, edge / 2, edge];
  return (
    <ResponsiveContainer width="100%" height={rows.length * 34 + 36}>
      <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 16, top: 4, bottom: 4 }}>
        <XAxis type="number" domain={[-edge, edge]} ticks={ticks} tickFormatter={(v) => v.toFixed(2)} stroke={c.grey} tick={{ fill: c.text }} fontSize={12} />
        <YAxis type="category" dataKey="name" width={230} tickLine={false} axisLine={false} fontSize={13} tick={{ fill: c.text }} />
        <ReferenceLine x={0} stroke={c.grey} />
        <Tooltip content={<Tip />} cursor={{ fill: c.cursor }} />
        <Bar dataKey="push" barSize={14} radius={3} isAnimationActive={false}>
          {rows.map((r) => (
            <Cell key={r.name} fill={r.push >= 0 ? c.blue : c.orange} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
