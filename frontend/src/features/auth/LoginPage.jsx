import { useState } from "react";
import { useAuth } from "../../auth/useAuth";
import { friendlyAuthError } from "../../services/auth";
import AuthShell from "./AuthShell";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function LoginPage({ onSwitchView }) {
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setInfo("");

    if (!EMAIL_RE.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      const result = await login(email.trim(), password);

      if (result.needsVerification) {
        setInfo(
          "Your email is not verified yet. Please enter the verification code we sent you."
        );
        onSwitchView("verify", { email: email.trim() });
      }
    } catch (err) {
      setError(friendlyAuthError(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      heading="Welcome Back"
      subheading="Sign in to manage your wedding seating."
      footer={
        <>
          New to Shaadi Seating Solver?{" "}
          <button
            type="button"
            className="auth-link-button"
            onClick={() => onSwitchView("register")}
          >
            Create an account
          </button>
        </>
      }
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {error && (
          <p className="auth-message auth-message-error" role="alert">
            {error}
          </p>
        )}
        {info && (
          <p className="auth-message auth-message-info" role="status">
            {info}
          </p>
        )}

        <div className="auth-field">
          <label htmlFor="login-email">Email address</label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div className="auth-field">
          <label htmlFor="login-password">Password</label>
          <div className="auth-password-wrap">
            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              placeholder="Your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button
              type="button"
              className="auth-password-toggle"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
        </div>

        <button
          type="submit"
          className="auth-submit"
          disabled={submitting}
        >
          {submitting ? "Signing in…" : "Sign In"}
        </button>

        <div style={{ textAlign: "center" }}>
          <button
            type="button"
            className="auth-link-button"
            onClick={() => onSwitchView("forgot")}
            disabled={submitting}
          >
            Forgot your password?
          </button>
        </div>
      </form>
    </AuthShell>
  );
}
