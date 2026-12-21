/**
 * Lightweight Amazon Cognito Identity Provider client using browser fetch.
 * Requires VITE_COGNITO_CLIENT_ID and VITE_COGNITO_REGION (no client secret).
 */

const CLIENT_ID = import.meta.env.VITE_COGNITO_CLIENT_ID || '';
const USER_POOL_ID = import.meta.env.VITE_COGNITO_USER_POOL_ID || '';
const REGION = import.meta.env.VITE_COGNITO_REGION || 'ap-south-1';

export function isCognitoConfigured() {
  return Boolean(CLIENT_ID && USER_POOL_ID);
}

async function cognitoRequest(action, payload) {
  const endpoint = `https://cognito-idp.${REGION}.amazonaws.com/`;
  const res = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': `AWSCognitoIdentityProviderService.${action}`,
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.message || data.__type || 'Authentication request failed.');
  }
  return data;
}

export function decodeJwtClaims(token) {
  try {
    const payload = token.split('.')[1];
    const normalized = payload.replace(/-/g, '+').replace(/_/g, '/');
    const decoded = atob(normalized);
    return JSON.parse(decoded);
  } catch {
    return {};
  }
}

export async function signUp({ email, password, fullName }) {
  return cognitoRequest('SignUp', {
    ClientId: CLIENT_ID,
    Username: email,
    Password: password,
    UserAttributes: [
      { Name: 'email', Value: email },
      ...(fullName ? [{ Name: 'name', Value: fullName }] : []),
    ],
  });
}

export async function confirmSignUp({ email, code }) {
  return cognitoRequest('ConfirmSignUp', {
    ClientId: CLIENT_ID,
    Username: email,
    ConfirmationCode: code,
  });
}

export async function signIn({ email, password }) {
  const res = await cognitoRequest('InitiateAuth', {
    AuthFlow: 'USER_PASSWORD_AUTH',
    ClientId: CLIENT_ID,
    AuthParameters: {
      USERNAME: email,
      PASSWORD: password,
    },
  });
  const result = res.AuthenticationResult;
  if (!result?.IdToken) {
    throw new Error('Authentication challenge required or token missing.');
  }
  return {
    idToken: result.IdToken,
    accessToken: result.AccessToken,
    refreshToken: result.RefreshToken,
    expiresIn: result.ExpiresIn,
    claims: decodeJwtClaims(result.IdToken),
  };
}

export async function forgotPassword({ email }) {
  return cognitoRequest('ForgotPassword', {
    ClientId: CLIENT_ID,
    Username: email,
  });
}

export async function confirmForgotPassword({ email, code, newPassword }) {
  return cognitoRequest('ConfirmForgotPassword', {
    ClientId: CLIENT_ID,
    Username: email,
    ConfirmationCode: code,
    Password: newPassword,
  });
}
