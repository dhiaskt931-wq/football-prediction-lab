import { createContext, useContext, useEffect, useState } from "react";

// Chart colours per theme. Charts are SVG drawn by Recharts, so they get their
// colours from here (JavaScript), the rest of the page from CSS variables.
// Blue/orange checked for colour-blind separation and contrast on each background.
export const CHART = {
  light: {
    blue: "#257de0", orange: "#f47230", grey: "#8a8f98", grid: "#eceef1", text: "#5b6472",
    tipBg: "#ffffff", tipBorder: "#e3e6eb", cursor: "rgba(0, 0, 0, 0.04)", heat: "37, 125, 224",
  },
  dark: {
    blue: "#4c9bf0", orange: "#ec7639", grey: "#9aa1ab", grid: "#262c35", text: "#a0a7b3",
    tipBg: "#1f252d", tipBorder: "#2f3640", cursor: "rgba(255, 255, 255, 0.05)", heat: "76, 155, 240",
  },
};

const ThemeContext = createContext(null);
const systemTheme = () => (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

export function ThemeProvider({ children }) {
  // a saved choice wins; without one, follow the system setting
  const [saved, setSaved] = useState(() => localStorage.getItem("theme"));
  const [system, setSystem] = useState(systemTheme);
  const theme = saved ?? system;

  useEffect(() => {
    const query = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => setSystem(systemTheme());
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    setSaved(next);
  };

  return <ThemeContext.Provider value={{ theme, toggle, colors: CHART[theme] }}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);
