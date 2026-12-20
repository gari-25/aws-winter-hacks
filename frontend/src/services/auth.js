import { Amplify } from "aws-amplify";
import {
  confirmResetPassword,
  confirmSignUp,
  fetchAuthSession,
  getCurrentUser,
  resendSignUpCode,
  resetPassword,
  signIn,
  signOut as amplifySignOut,
  signUp,
} from "aws-amplify/auth";

const REGION = import.meta.env.VITE_AWS_REGION;
const USER_POOL_ID = import.meta.env.VITE_COGNITO_USER_POOL_ID;
const CLIENT_ID = import.meta.env.VITE_COGNITO_CLIENT_ID;

let configured = false;
const unauthorizedListeners = new Set();

export function isAuthConfigured() {
  return Boolean(REGION && USER_POOL_ID && CLIENT_ID);
}

export function authConfigStatus() {
  return {
    region: Boolean(REGION),
    userPoolId: Boolean(USER_POOL_ID),
    clientId: Boolean(CLIENT_ID),
  };
}

export function configureAuth() {
  if (!isAuthConfigured() || configured) {
    return configured;
  }

  Amplify.configure({
    Auth: {
      Cognito: {
        userPoolId: USER_POOL_ID,
        userPoolClientId: CLIENT_ID,
        ...(REGION ? { region: REGION } : {}),
        loginWith: { email: true },
        signUpVerificationMethod: "code",
      },
    },
  });

  configured = true;
  return true;
}

// ---- Session ------------------------------------------------------------

export async function getSessionUser() {
  try {
    const user = await getCurrentUser();
    return {
      username: user.username,
      userId: user.userId,
    };
  } catch {
    return null;
  }
}

export async function getAccessToken() {
  try {
    const session = await fetchAuthSession();
    return session.tokens?.accessToken?.toString() || null;
  } catch {
    return null;
  }
}

export async function getAuthHeaders() {
  const token = await getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export function onUnauthorized(listener) {
  unauthorizedListeners.add(listener);
  return () => unauthorizedListeners.delete(listener);
}

export function notifyUnauthorized() {
  unauthorizedListeners.forEach((listener) => listener());
}

// ---- Auth operations ----------------------------------------------------

export async function registerUser({ name, email, password }) {
  const output = await signUp({
    username: email,
    password,
    options: {
      userAttributes: {
        email,
        ...(name ? { name } : {}),
      },
    },
  });
  return output;
}

export async function confirmRegistration(email, code) {
  return confirmSignUp({
    username: email,
    confirmationCode: code,
  });
}

export async function resendVerificationCode(email) {
  return resendSignUpCode({ username: email });
}

// Returns { signedIn: true } or { signedIn: false, needsVerification: true }
// when the account exists but has not confirmed its email yet.
export async function loginUser(email, password) {
  const output = await signIn({ username: email, password });

  if (output.isSignedIn) {
    return { signedIn: true };
  }

  const step = output.nextStep?.signInStep;
  if (step === "CONFIRM_SIGN_UP") {
    return { signedIn: false, needsVerification: true };
  }

  throw new Error(
    `Sign-in requires an additional step (${step || "unknown"}) that is not supported yet.`
  );
}

export async function logoutUser() {
  try {
    await amplifySignOut();
  } catch {
    // Already signed out or no session — treat as success.
  }
}

export async function requestPasswordReset(email) {
  return resetPassword({ username: email });
}

export async function confirmPasswordReset(email, code, newPassword) {
  return confirmResetPassword({
    username: email,
    confirmationCode: code,
    newPassword,
  });
}

// ---- Error helpers ------------------------------------------------------

export function friendlyAuthError(err) {
  const name = err?.name || "";
  const message = err?.message || "";

  const map = {
    UserNotFoundException: "No account found for this email address.",
    NotAuthorizedException: "Incorrect email or password.",
    UserNotConfirmedException:
      "Your email is not verified yet. Please check your inbox for the verification code.",
    CodeMismatchException: "The verification code is incorrect. Please try again.",
    ExpiredCodeException: "The verification code has expired. Please request a new one.",
    LimitExceededException:
      "Too many attempts. Please wait a moment and try again.",
    UsernameExistsException: "An account with this email already exists.",
    InvalidPasswordException:
      "Password does not meet the requirements (minimum 8 characters, with letters and numbers).",
    InvalidParameterException: message || "Please check the information you entered.",
    PasswordResetRequiredException:
      "A password reset is required for this account. Please use 'Forgot password'.",
  };

  if (map[name]) {
    return map[name];
  }

  if (/password/i.test(message) && /policy|requirements/i.test(message)) {
    return "Password does not meet the requirements (minimum 8 characters, with letters and numbers).";
  }

  return message || "Something went wrong. Please try again.";
}

export function isAuthError(err) {
  return Boolean(err?.name) && /Exception$/.test(err.name);
}
