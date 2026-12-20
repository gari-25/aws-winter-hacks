import { useState } from "react";
import { authConfigStatus } from "../../services/auth";
import AuthShell from "./AuthShell";
import LoginPage from "./LoginPage";
import RegisterPage from "./RegisterPage";
import VerifyEmailPage from "./VerifyEmailPage";
import ForgotPasswordPage from "./ForgotPasswordPage";

function AuthNotConfigured() {
  const status = authConfigStatus();
  const missing = Object.entries(status)
    .filter(([, present]) => !present)
    .map(([key]) => key);

  return (
    <AuthShell
      heading="Authentication Setup Required"
      subheading="Cognito is not configured for this deployment yet."
    >
      <div className="auth-not-configured" role="note">
        <p style={{ marginTop: 0 }}>
          Sign-in is managed by AWS Cognito. To enable it, set the following
          environment variables and rebuild the frontend:
        </p>
        <ul style={{ margin: "8px 0 0", paddingLeft: 20 }}>
          <li>
            <code>VITE_AWS_REGION</code>
            {status.region ? " ✓" : " — missing"}
          </li>
          <li>
            <code>VITE_COGNITO_USER_POOL_ID</code>
            {status.userPoolId ? " ✓" : " — missing"}
          </li>
          <li>
            <code>VITE_COGNITO_CLIENT_ID</code>
            {status.clientId ? " ✓" : " — missing"}
          </li>
        </ul>
        {missing.length > 0 && (
          <p style={{ marginBottom: 0 }}>
            Missing: {missing.join(", ")}. These values come from the Cognito
            User Pool created by the AWS team — do not hardcode them.
          </p>
        )}
      </div>
    </AuthShell>
  );
}

function AuthLoading() {
  return (
    <AuthShell heading="Welcome" subheading="Restoring your session…">
      <p className="auth-message auth-message-info" role="status">
        Please wait while we check your sign-in status.
      </p>
    </AuthShell>
  );
}

export default function AuthScreens() {
  const [view, setView] = useState("login");
  const [verifyEmail, setVerifyEmail] = useState("");

  function switchView(next, params = {}) {
    setView(next);
    if (params.email) {
      setVerifyEmail(params.email);
    }
  }

  switch (view) {
    case "register":
      return <RegisterPage onSwitchView={switchView} />;
    case "verify":
      return (
        <VerifyEmailPage
          email={verifyEmail}
          onVerified={() => switchView("login")}
          onSwitchView={switchView}
        />
      );
    case "forgot":
      return <ForgotPasswordPage onSwitchView={switchView} />;
    case "login":
    default:
      return <LoginPage onSwitchView={switchView} />;
  }
}

export { AuthNotConfigured, AuthLoading };
