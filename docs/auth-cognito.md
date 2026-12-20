# Cognito Authentication — Setup & Integration Notes

## Status

Frontend authentication is implemented with **AWS Amplify Auth v6** and is
**placeholder-driven**: it activates only when the three `VITE_*` environment
variables below are set. Until then the app shows an "Authentication Setup
Required" screen listing the missing variables — no fake login is simulated.

## Frontend environment variables

Set these in `frontend/.env.local` (local dev) and in the Amplify build
environment (production):

| Variable | Value |
|---|---|
| `VITE_AWS_REGION` | Region of the User Pool, e.g. `us-east-1` |
| `VITE_COGNITO_USER_POOL_ID` | User Pool ID, e.g. `us-east-1_XXXXXXXXX` |
| `VITE_COGNITO_CLIENT_ID` | App Client ID of a **public** app client (no secret) |

These must come from the Cognito User Pool being provisioned by the AWS team.
Do not hardcode them in source.

## Expected Cognito configuration (for the AWS team)

- User Pool with **email** sign-in (`loginWith: { email: true }` is configured
  client-side).
- App client must allow: `ALLOW_USER_SRP_AUTH` (and `ALLOW_REFRESH_TOKEN_AUTH`
  for session refresh).
- Required attributes: `email` (and optionally `name`, sent at sign-up).
- Verification: **verification code via email** (`signUpVerificationMethod:
  "code"`). SES or Cognito default email must be configured to deliver codes.
- Password policy must accept ≥8 characters (client enforces this minimum;
  Cognito policy may be stricter).

## Implemented flows

- Sign up (`signUp`) → email verification code (`confirmSignUp`,
  `resendSignUpCode`)
- Sign in (`signIn`) incl. redirect to verification when the account is
  unconfirmed
- Session persistence across refresh via Amplify's default token storage
- Sign out (`signOut`) from the nav bar
- Password reset (`resetPassword` → `confirmResetPassword`)
- 401 responses from the API trigger automatic sign-out

## API token attachment

`src/services/api.js` attaches `Authorization: Bearer <accessToken>` to every
request via `fetchAuthSession()`. The two `/allocate` calls in `App.jsx`
receive the same header. Tokens are never logged.

## Pending AWS / backend work (NOT done — coordinate with AWS team)

1. **API Gateway Cognito authorizer** — attach a Cognito User Pool authorizer
   to the HTTP API and require it on all routes, or validate the JWT in the
   API Lambda.
2. **Wedding ownership** — `weddingId` is currently a client-generated UUID
   in `localStorage`. It is **not** proof of ownership. Backend must map
   `weddings.userId = <Cognito `sub` claim>` and verify ownership on every
   `/weddings/{id}/...` request (extract `sub` from the JWT, never trust a
   client-supplied user ID). Schema addition: `userId` field on `weddings`
   documents + index; optional migration of existing docs.
3. **CORS** — ensure `Authorization` header is allowed on the API Gateway CORS
   configuration.
4. Until the authorizer is live, the Bearer token is sent but not enforced —
   treat the API as public and do not store sensitive data.
