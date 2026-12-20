import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

// tidy axis ticks: the smallest step from 1, 2, 5, 10, 20, 50, ... that needs at most 6 ticks
function niceTicks(values) {
  const lo = Math.min(...values), hi = Math.max(...values);
  for (const step of [1, 2, 5, 10, 20, 25, 50, 100, 200, 500]) {
    const start = Math.floor(lo / step) * step, end = Math.ceil(hi / step) * step;
    if ((end - start) / step <= 5) return Array.from({ length: (end - start) / step + 1 }, (_, i) => start + i * step);
  }
  return undefined;
}

const month = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" });

// A simple line chart: one shared x-axis (date), one y-axis.
// lines = [{ key, name, color }], reference = y value of a dashed line (e.g. league average).
export default function LineCard({ data, lines, unit = "", reference, referenceLabel, height = 260, xKey = "date", xFormat = month }) {
  const values = data.flatMap((d) => lines.map((l) => d[l.key])).filter((v) => v != null);
  if (reference != null) values.push(reference);
  const ticks = niceTicks(values);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="#eceef1" vertical={false} />
        <XAxis dataKey={xKey} tickFormatter={xFormat} stroke="#8a8f98" fontSize={12} minTickGap={24} />
        <YAxis stroke="#8a8f98" fontSize={12} width={52} unit={unit} ticks={ticks}
          domain={ticks ? [ticks[0], ticks[ticks.length - 1]] : ["auto", "auto"]} />
        {reference != null && (
          <ReferenceLine y={reference} stroke="#8a8f98" strokeDasharray="4 4"
            label={{ value: referenceLabel, position: "insideTopRight", fill: "#5b6472", fontSize: 12 }} />
        )}
        <Tooltip labelFormatter={xFormat} formatter={(v, name) => [`${Number(v).toFixed(1)}${unit}`, name]}
          contentStyle={{ borderRadius: 8, borderColor: "#e3e6eb", fontSize: 13 }} />
        {lines.length > 1 && <Legend iconType="plainline" wrapperStyle={{ fontSize: 13 }} />}
        {lines.map((l) => (
          <Line key={l.key} dataKey={l.key} name={l.name} stroke={l.color} strokeWidth={2} dot={false}
            activeDot={{ r: 4 }} isAnimationActive={false} connectNulls />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
