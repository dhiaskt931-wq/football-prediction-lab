export const pct = (value, digits = 0) => (value == null ? "–" : `${(100 * value).toFixed(digits)}%`);
export const num = (value, digits = 2) => (value == null ? "–" : value.toFixed(digits));
export const signed = (value, digits = 1) => (value == null ? "–" : `${value > 0 ? "+" : ""}${value.toFixed(digits)}`);
export const date = (iso) =>
  iso ? new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "–";
