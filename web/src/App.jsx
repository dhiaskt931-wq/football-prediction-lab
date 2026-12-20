import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { SCHEMA_VERSION } from "./api.js";
import { date } from "./format.js";
import { useTheme } from "./theme.jsx";
import { useApi } from "./useApi.js";
import Accuracy from "./pages/Accuracy.jsx";
import Forecasts from "./pages/Forecasts.jsx";
import NotFound from "./pages/NotFound.jsx";
import Teams from "./pages/Teams.jsx";
import XgCalculator from "./pages/XgCalculator.jsx";

const PAGES = [
  { path: "/forecasts", label: "Matchday forecasts" },
  { path: "/teams", label: "Team ratings" },
  { path: "/accuracy", label: "Accuracy" },
  { path: "/xg", label: "xG calculator" },
];

export default function App() {
  const health = useApi("/health");
  const { theme, toggle } = useTheme();
  const info = health.data;
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-dot" aria-hidden="true" />
          Bundesliga Forecast Lab
        </div>
        <nav className="nav">
          {PAGES.map((p) => (
            <NavLink key={p.path} to={p.path} className={({ isActive }) => (isActive ? "active" : "")}>
              {p.label}
            </NavLink>
          ))}
          <button type="button" className="theme-toggle" onClick={toggle} aria-pressed={theme === "dark"}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}>
            <span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span>
            {theme === "dark" ? "Light" : "Dark"}
          </button>
        </nav>
      </header>

      {health.waking && (
        <div className="banner info">Waking up the server… (free hosting sleeps when nobody visits; this takes up to a minute)</div>
      )}
      {health.error && (
        <div className="banner error">The API is not reachable ({health.error.message}). Please try again in a minute.</div>
      )}
      {info && info.schema_version !== SCHEMA_VERSION && (
        <div className="banner error">
          The data has schema {info.schema_version}, this app expects {SCHEMA_VERSION}. Update the app.
        </div>
      )}

      <main className="main">
        <Routes>
          <Route path="/" element={<Navigate to="/forecasts" replace />} />
          <Route path="/forecasts" element={<Forecasts />} />
          <Route path="/teams" element={<Teams />} />
          <Route path="/accuracy" element={<Accuracy />} />
          <Route path="/xg" element={<XgCalculator />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>

      <footer className="footer">
        <p>{info?.notice ?? "Forecasts and analysis only. No betting advice."}</p>
        {info && (
          <p className="muted">
            {info.league} {info.season} · data until {date(info.data_until)} · model v{info.model_version}
          </p>
        )}
      </footer>
    </div>
  );
}
