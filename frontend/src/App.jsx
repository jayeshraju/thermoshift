import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import { AuthProvider, useAuth } from './context/AuthContext.jsx';
import { ShiftProvider } from './context/ShiftContext.jsx';
import ActionsPage from './pages/ActionsPage.jsx';
import AuthPage from './pages/AuthPage.jsx';
import ForecastPage from './pages/ForecastPage.jsx';
import HistoryPage from './pages/HistoryPage.jsx';
import InsightsPage from './pages/InsightsPage.jsx';
import LocationPage from './pages/LocationPage.jsx';
import OverviewPage from './pages/OverviewPage.jsx';
import ProfilePage from './pages/ProfilePage.jsx';

function ProtectedRoute({ children }) {
  const { cognitoEnabled, isAuthenticated } = useAuth();
  if (cognitoEnabled && !isAuthenticated) {
    return <Navigate to="/auth" replace />;
  }
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ShiftProvider>
          <Routes>
            <Route path="/auth" element={<AuthPage />} />
            <Route
              path="/*"
              element={
                <ProtectedRoute>
                  <Layout>
                    <Routes>
                      <Route path="/" element={<OverviewPage />} />
                      <Route path="/forecast" element={<ForecastPage />} />
                      <Route path="/insights" element={<InsightsPage />} />
                      <Route path="/actions" element={<ActionsPage />} />
                      <Route path="/location" element={<LocationPage />} />
                      <Route path="/history" element={<HistoryPage />} />
                      <Route path="/profile" element={<ProfilePage />} />
                      <Route path="*" element={<Navigate to="/" replace />} />
                    </Routes>
                  </Layout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </ShiftProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
