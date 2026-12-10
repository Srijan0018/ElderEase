import { Link } from "react-router-dom";
import { PublicLayout } from "../components/Shell";

export default function NotFound() {
  return (
    <PublicLayout>
      <div className="container page" style={{ maxWidth: "640px" }}>
        <div className="card center">
          <p className="eyebrow">Page not found</p>
          <h1>We could not find that page</h1>
          <p className="muted">
            The address may be typed incorrectly, or the page may have moved. You can return to the
            home page or sign in.
          </p>
          <div className="actions" style={{ justifyContent: "center" }}>
            <Link className="button button--primary" to="/">
              Home
            </Link>
            <Link className="button button--secondary" to="/signin">
              Sign in
            </Link>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
}
