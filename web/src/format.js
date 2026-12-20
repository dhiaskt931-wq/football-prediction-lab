export const pct = (value, digits = 0) => (value == null ? "–" : `${(100 * value).toFixed(digits)}%`);
export const num = (value, digits = 2) => (value == null ? "–" : value.toFixed(digits));
export const signed = (value, digits = 1) => {
  if (value == null) return "–";
  const text = Math.abs(value).toFixed(digits);
  if (Number(text) === 0) return text; // no "-0"
  return `${value > 0 ? "+" : "−"}${text}`;
};
export const date = (iso) =>
  iso ? new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "–";
