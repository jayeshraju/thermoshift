import React from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  CheckSquare,
  CloudSun,
  Compass,
  History,
  LayoutDashboard,
  LogIn,
  LogOut,
  Snowflake,
  UserCircle2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { useShift } from '../context/ShiftContext.jsx';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/forecast', label: 'Hourly Forecast', icon: CloudSun },
  { to: '/insights', label: 'Insights', icon: Activity },
  { to: '/actions', label: 'Action Center', icon: CheckSquare },
  { to: '/location', label: 'Location', icon: Compass },
  { to: '/history', label: 'History', icon: History },
  { to: '/profile', label: 'Profile', icon: UserCircle2 },
];

export default function Layout({ children }) {
  const { apiStatus } = useShift();
  const { isSignedInAccount, currentUser, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="app-shell">
      <header className="topbar">
        <NavLink className="brand" to="/">
          <span className="brand-mark">
            <Snowflake size={19} />
          </span>
          <span>
            thermo<span>shift</span>
          </span>
        </NavLink>
        <nav className="topnav" aria-label="Primary dashboard navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={15} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="topbar-right">
          <span className={`api-pill ${apiStatus}`}>
            <span className="status-dot" />
            {apiStatus === 'connected' ? 'API connected' : apiStatus === 'checking' ? 'Connecting…' : 'API offline'}
          </span>
          {isSignedInAccount && currentUser ? (
            <>
              <span className="role-pill" title={currentUser.email}>
                {currentUser.role}
              </span>
              <button
                type="button"
                className="icon-button"
                onClick={() => {
                  logout();
                  navigate('/auth');
                }}
                title={`Sign out (${currentUser.email})`}
                aria-label="Sign out"
              >
                <LogOut size={14} />
              </button>
            </>
          ) : (
            <Link to="/auth" className="signin-pill">
              <LogIn size={13} /> Sign In
            </Link>
          )}
        </div>
      </header>

      <main className="main-content dashboard-main">{children}</main>

      <footer className="footer">
        <span>
          THERMOSHIFT <b>·</b> WINTER WORKFORCE PLANNING
        </span>
        <span>Weather: Open-Meteo · Planning guidance, not an official safety standard</span>
      </footer>
    </div>
  );
}
