import { useTheme } from "../theme.jsx";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

// tidy axis ticks: the smallest step from 0.01, 0.02, 0.05, ... 500 that needs at most 6 ticks
function niceTicks(values) {
  const lo = Math.min(...values), hi = Math.max(...values);
  for (const step of [0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 500]) {
    const start = Math.floor(lo / step + 1e-9) * step, end = Math.ceil(hi / step - 1e-9) * step;
    const count = Math.round((end - start) / step);
    if (count <= 5) return Array.from({ length: count + 1 }, (_, i) => Number((start + i * step).toFixed(2)));
  }
  return undefined;
}

const month = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" });

// A simple line chart: one shared x-axis (date), one y-axis.
// lines = [{ key, name, color }], reference = y value of a dashed line (e.g. league average).
export default function LineCard({ data, lines, unit = "", reference, referenceLabel, height = 260, xKey = "date", xFormat = month, digits = 1, referencePosition = "insideTopRight" }) {
  const values = data.flatMap((d) => lines.map((l) => d[l.key])).filter((v) => v != null);
  if (reference != null) values.push(reference);
  const ticks = niceTicks(values);
  const { colors: c } = useTheme();
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
        <CartesianGrid stroke={c.grid} vertical={false} />
        <XAxis dataKey={xKey} tickFormatter={xFormat} stroke={c.grey} tick={{ fill: c.text }} fontSize={12} minTickGap={24} />
        <YAxis stroke={c.grey} tick={{ fill: c.text }} fontSize={12} width={52} unit={unit} ticks={ticks}
          domain={ticks ? [ticks[0], ticks[ticks.length - 1]] : ["auto", "auto"]} />
        {reference != null && (
          <ReferenceLine y={reference} stroke={c.grey} strokeDasharray="4 4"
            label={{ value: referenceLabel, position: referencePosition, fill: c.text, fontSize: 12 }} />
        )}
        <Tooltip labelFormatter={xFormat} formatter={(v, name) => [`${Number(v).toFixed(digits)}${unit}`, name]}
          contentStyle={{ borderRadius: 8, borderColor: c.tipBorder, background: c.tipBg, fontSize: 13 }}
          labelStyle={{ color: c.text }} />
        {lines.length > 1 && <Legend iconType="plainline" wrapperStyle={{ fontSize: 13 }} />}
        {lines.map((l) => (
          <Line key={l.key} dataKey={l.key} name={l.name} stroke={c[l.color] ?? l.color} strokeWidth={2} dot={false}
            activeDot={{ r: 4 }} isAnimationActive={false} connectNulls />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
