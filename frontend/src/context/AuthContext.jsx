import React, { createContext, useContext, useMemo, useState } from 'react';
import * as cognito from '../services/cognitoClient.js';
import { API_BASE } from '../utils/formatters.js';

const SESSION_KEY = 'thermoshift_auth_session_v1';

function readSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const cognitoEnabled = cognito.isCognitoConfigured();
  const [session, setSession] = useState(readSession);

  function persistSession(next) {
    setSession(next);
    try {
      if (next) {
        sessionStorage.setItem(SESSION_KEY, JSON.stringify(next));
      } else {
        sessionStorage.removeItem(SESSION_KEY);
      }
    } catch {
      // Ignore storage errors
    }
  }

  async function login(email, password) {
    if (cognitoEnabled) {
      const result = await cognito.signIn({ email, password });
      const claims = result.claims || {};
      const groups = claims['cognito:groups'] || [];
      const role = groups.includes('admin')
        ? 'admin'
        : groups.includes('supervisor')
        ? 'supervisor'
        : 'worker';

      const next = {
        idToken: result.idToken,
        accessToken: result.accessToken,
        refreshToken: result.refreshToken,
        userId: claims.sub,
        email: claims.email || email,
        fullName: claims.name || '',
        role,
      };
      persistSession(next);
      return next;
    }

    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || 'Invalid email or password.');
    }
    const next = {
      idToken: data.token,
      userId: data.user.userId,
      email: data.user.email,
      fullName: data.user.fullName || '',
      role: data.user.role || 'worker',
    };
    persistSession(next);
    return next;
  }

  async function register({ email, password, fullName, role = 'worker' }) {
    if (cognitoEnabled) {
      return cognito.signUp({ email, password, fullName });
    }
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, fullName, role }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || 'Registration failed.');
    }
    const next = {
      idToken: data.token,
      userId: data.user.userId,
      email: data.user.email,
      fullName: data.user.fullName || '',
      role: data.user.role || 'worker',
    };
    persistSession(next);
    return next;
  }

  function logout() {
    persistSession(null);
  }

  const isAuthenticated = cognitoEnabled ? Boolean(session?.idToken) : true;
  const isSignedInAccount = Boolean(session?.idToken);

  const currentUser = useMemo(() => {
    if (session?.userId) {
      return {
        userId: session.userId,
        email: session.email,
        fullName: session.fullName || '',
        role: session.role || 'worker',
      };
    }
    if (!cognitoEnabled) {
      return { userId: 'local-dev-user', email: 'Guest session', role: 'worker' };
    }
    return null;
  }, [cognitoEnabled, session]);

  const authHeaders = useMemo(() => {
    if (session?.idToken) {
      return { Authorization: `Bearer ${session.idToken}` };
    }
    return {
      'X-Dev-User': 'local-dev-user',
      'X-Dev-Role': 'worker',
    };
  }, [session]);

  return (
    <AuthContext.Provider
      value={{
        cognitoEnabled,
        isAuthenticated,
        isSignedInAccount,
        currentUser,
        authHeaders,
        login,
        register,
        logout,
        signUp: register,
        confirmSignUp: cognito.confirmSignUp,
        forgotPassword: cognito.forgotPassword,
        confirmForgotPassword: cognito.confirmForgotPassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
