import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Lock,
  Mail,
  ShieldCheck,
  Snowflake,
  User,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';

export default function AuthPage() {
  const {
    cognitoEnabled,
    login,
    register,
    confirmSignUp,
    forgotPassword,
    confirmForgotPassword,
  } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState('login'); // login | register | verify | forgot | reset
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('worker');
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setNotice('');
    setLoading(true);
    try {
      if (mode === 'login') {
        await login(email.trim(), password);
        navigate('/');
      } else if (mode === 'register') {
        await register({
          email: email.trim(),
          password,
          fullName: fullName.trim(),
          role,
        });
        if (cognitoEnabled) {
          setNotice('Account created. Check your email for the verification code.');
          setMode('verify');
        } else {
          navigate('/');
        }
      } else if (mode === 'verify') {
        await confirmSignUp({ email: email.trim(), code: code.trim() });
        setNotice('Email verified. You can now sign in.');
        setMode('login');
      } else if (mode === 'forgot') {
        await forgotPassword({ email: email.trim() });
        setNotice('Reset code sent to your email.');
        setMode('reset');
      } else if (mode === 'reset') {
        await confirmForgotPassword({ email: email.trim(), code: code.trim(), newPassword: password });
        setNotice('Password reset complete. Sign in with your new password.');
        setMode('login');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-split">
      <div
        className="auth-visual"
        style={{ backgroundImage: "url('/images/warmup-shelter.jpg')" }}
      >
        <div className="auth-visual-overlay">
          <Link to="/" className="auth-back-link">
            <ArrowLeft size={14} /> Back to dashboard
          </Link>
          <div className="auth-visual-copy">
            <span className="eyebrow">
              <span className="eyebrow-line" /> WINTER WORKFORCE SECURITY
            </span>
            <h2>Protect shift plans &amp; team history.</h2>
            <p>
              Sign in or create an account to save your shift assessments, track completed safety actions, and
              coordinate warm-up breaks across winter work sites.
            </p>
            <div className="auth-security-badges">
              <span>
                <ShieldCheck size={14} /> {cognitoEnabled ? 'Amazon Cognito JWT' : 'PBKDF2 + Signed JWT'}
              </span>
              <span>
                <Lock size={14} /> User-isolated records
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="auth-form-pane">
        <div className="auth-card panel">
          <div className="auth-brand">
            <span className="brand-mark">
              <Snowflake size={19} />
            </span>
            <div>
              <span className="step-label">
                {cognitoEnabled ? 'AMAZON COGNITO AUTH' : 'THERMOSHIFT ACCOUNT'}
              </span>
              <h1>
                {mode === 'login' && 'Sign in to ThermoShift'}
                {mode === 'register' && 'Create your account'}
                {mode === 'verify' && 'Verify your email'}
                {mode === 'forgot' && 'Reset password'}
                {mode === 'reset' && 'Set new password'}
              </h1>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            {mode === 'register' && (
              <>
                <label className="field-label" htmlFor="authName">
                  Full name
                </label>
                <div className="input-wrap" style={{ marginBottom: 12 }}>
                  <User size={15} />
                  <input
                    id="authName"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Your name"
                    required
                  />
                </div>
              </>
            )}

            <label className="field-label" htmlFor="authEmail">
              Email address
            </label>
            <div className="input-wrap" style={{ marginBottom: 12 }}>
              <Mail size={15} />
              <input
                id="authEmail"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                required
              />
            </div>

            {mode === 'register' && !cognitoEnabled && (
              <>
                <label className="field-label" htmlFor="authRole">
                  Account role
                </label>
                <div className="select-wrap" style={{ marginBottom: 12 }}>
                  <select id="authRole" value={role} onChange={(e) => setRole(e.target.value)}>
                    <option value="worker">Outdoor Worker</option>
                    <option value="supervisor">Workforce Supervisor</option>
                  </select>
                </div>
              </>
            )}

            {(mode === 'verify' || mode === 'reset') && (
              <>
                <label className="field-label" htmlFor="authCode">
                  Verification code
                </label>
                <div className="input-wrap" style={{ marginBottom: 12 }}>
                  <input
                    id="authCode"
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    placeholder="6-digit code"
                    required
                  />
                </div>
              </>
            )}

            {(mode === 'login' || mode === 'register' || mode === 'reset') && (
              <>
                <label className="field-label" htmlFor="authPass">
                  {mode === 'reset' ? 'New password' : 'Password'}
                </label>
                <div className="input-wrap" style={{ marginBottom: 16 }}>
                  <Lock size={15} />
                  <input
                    id="authPass"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    minLength={8}
                    required
                  />
                </div>
              </>
            )}

            <button type="submit" className="primary-button" disabled={loading}>
              {loading
                ? 'Please wait…'
                : mode === 'login'
                  ? 'Sign in'
                  : mode === 'register'
                    ? 'Create account & sign in'
                    : 'Continue'}
            </button>
          </form>

          {error && (
            <div className="alert error" role="alert">
              <AlertCircle size={15} /> {error}
            </div>
          )}
          {notice && (
            <div className="alert success" role="status">
              <CheckCircle2 size={15} /> {notice}
            </div>
          )}

          <div className="auth-links">
            {mode !== 'login' && (
              <button type="button" className="text-link-button" onClick={() => setMode('login')}>
                Back to sign in
              </button>
            )}
            {mode === 'login' && (
              <>
                <button type="button" className="text-link-button" onClick={() => setMode('register')}>
                  Create account
                </button>
                {cognitoEnabled && (
                  <button type="button" className="text-link-button" onClick={() => setMode('forgot')}>
                    Forgot password?
                  </button>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
