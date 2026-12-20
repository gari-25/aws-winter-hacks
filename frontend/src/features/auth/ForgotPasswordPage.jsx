import { useState } from "react";
import AuthShell from "./AuthShell";
import {
  confirmPasswordReset,
  friendlyAuthError,
  isAuthError,
  requestPasswordReset,
} from "../../services/auth";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;

export default function ForgotPasswordPage({ onSwitchView }) {
  const [step, setStep] = useState("request"); // "request" | "reset"
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleRequest(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!EMAIL_RE.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    setSubmitting(true);
    try {
      await requestPasswordReset(email.trim());
      setStep("reset");
      setSuccess(
        "If an account exists for this email, a verification code has been sent."
      );
    } catch (err) {
      setError(
        isAuthError(err) ? friendlyAuthError(err) : "Could not send reset code. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReset(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!code.trim()) {
      setError("Please enter the verification code from your email.");
      return;
    }
    if (newPassword.length < MIN_PASSWORD_LENGTH) {
      setError(`Password must be at least ${MIN_PASSWORD_LENGTH} characters.`);
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await confirmPasswordReset(email.trim(), code.trim(), newPassword);
      setSuccess("Your password has been reset. You can now sign in.");
      setTimeout(() => onSwitchView("login"), 1500);
    } catch (err) {
      setError(
        isAuthError(err) ? friendlyAuthError(err) : "Password reset failed. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      heading="Reset Your Password"
      subheading={
        step === "request"
          ? "Enter your email and we'll send you a reset code."
          : `Enter the code sent to ${email} and choose a new password.`
      }
      footer={
        <>
          Remembered it?{" "}
          <button
            type="button"
            className="auth-link-button"
            onClick={() => onSwitchView("login")}
            disabled={submitting}
          >
            Back to sign in
          </button>
        </>
      }
    >
      {step === "request" ? (
        <form className="auth-form" onSubmit={handleRequest} noValidate>
          {error && (
            <p className="auth-message auth-message-error" role="alert">
              {error}
            </p>
          )}

          <div className="auth-field">
            <label htmlFor="forgot-email">Email address</label>
            <input
              id="forgot-email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <button type="submit" className="auth-submit" disabled={submitting}>
            {submitting ? "Sending code…" : "Send Reset Code"}
          </button>
        </form>
      ) : (
        <form className="auth-form" onSubmit={handleReset} noValidate>
          {error && (
            <p className="auth-message auth-message-error" role="alert">
              {error}
            </p>
          )}
          {success && (
            <p className="auth-message auth-message-success" role="status">
              {success}
            </p>
          )}

          <div className="auth-field">
            <label htmlFor="reset-code">Verification code</label>
            <input
              id="reset-code"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="6-digit code"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              required
            />
          </div>

          <div className="auth-field">
            <label htmlFor="reset-password">New password</label>
            <div className="auth-password-wrap">
              <input
                id="reset-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                placeholder="At least 8 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={MIN_PASSWORD_LENGTH}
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

          <div className="auth-field">
            <label htmlFor="reset-confirm">Confirm new password</label>
            <input
              id="reset-confirm"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              placeholder="Repeat new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
            />
          </div>

          <button type="submit" className="auth-submit" disabled={submitting}>
            {submitting ? "Resetting…" : "Reset Password"}
          </button>

          <div style={{ textAlign: "center" }}>
            <button
              type="button"
              className="auth-link-button"
              onClick={() => {
                setStep("request");
                setError("");
                setSuccess("");
              }}
              disabled={submitting}
            >
              Use a different email
            </button>
          </div>
        </form>
      )}
    </AuthShell>
  );
}
