import goldDivider from "../../assets/ornaments/gold-divider.png";
import "./auth.css";

export default function AuthShell({ heading, subheading, children, footer }) {
  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <p className="auth-brand-eyebrow">The Celebration Begins Here</p>
          <h1 className="auth-brand-title">
            Shaadi <span>Seating</span> Solver
          </h1>
          <p className="auth-brand-script">
            Thoughtful seating. Seamless celebrations.
          </p>
          <img
            src={goldDivider}
            alt=""
            aria-hidden="true"
            style={{ marginTop: 14, opacity: 0.85 }}
          />
        </div>

        {heading && <h2 className="auth-heading">{heading}</h2>}
        {subheading && <p className="auth-subheading">{subheading}</p>}

        {children}

        {footer && <div className="auth-footer">{footer}</div>}
      </div>
    </div>
  );
}
