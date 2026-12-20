import { Link } from "react-router-dom";

// Shown for any address that is not one of the four pages.
export default function NotFound() {
  return (
    <section>
      <h1>Page not found</h1>
      <p className="lead">This page does not exist.</p>
      <p>
        Go to the <Link to="/forecasts">matchday forecasts</Link>, the <Link to="/teams">team ratings</Link>, the{" "}
        <Link to="/accuracy">accuracy</Link> page or the <Link to="/xg">xG calculator</Link>.
      </p>
    </section>
  );
}
