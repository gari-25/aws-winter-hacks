import { useState } from "react";
import AuthShell from "./AuthShell";
import {
  confirmRegistration,
  friendlyAuthError,
  isAuthError,
  resendVerificationCode,
} from "../../services/auth";

export default function VerifyEmailPage({ email, onVerified, onSwitchView }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);

  async function handleConfirm(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!code.trim()) {
      setError("Please enter the verification code from your email.");
      return;
    }

    setSubmitting(true);
    try {
      await confirmRegistration(email, code.trim());
      setSuccess("Email verified successfully. You can now sign in.");
      setTimeout(() => onVerified?.(), 1200);
    } catch (err) {
      setError(
        isAuthError(err) ? friendlyAuthError(err) : "Verification failed. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    setError("");
    setSuccess("");
    setResending(true);
    try {
      await resendVerificationCode(email);
      setSuccess("A new verification code has been sent to your email.");
    } catch (err) {
      setError(
        isAuthError(err) ? friendlyAuthError(err) : "Could not resend the code. Please try again."
      );
    } finally {
      setResending(false);
    }
  }

  return (
    <AuthShell
      heading="Verify Your Email"
      subheading={
        email
          ? `We sent a verification code to ${email}.`
          : "Enter the verification code we sent you."
      }
      footer={
        <>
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
      <form className="auth-form" onSubmit={handleConfirm} noValidate>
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
          <label htmlFor="verify-code">Verification code</label>
          <input
            id="verify-code"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="6-digit code"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            required
          />
        </div>

        <button type="submit" className="auth-submit" disabled={submitting}>
          {submitting ? "Verifying…" : "Confirm Email"}
        </button>

        <div style={{ textAlign: "center" }}>
          <button
            type="button"
            className="auth-link-button"
            onClick={handleResend}
            disabled={resending || submitting}
          >
            {resending ? "Sending…" : "Resend verification code"}
          </button>
        </div>
      </form>
    </AuthShell>
  );
}
