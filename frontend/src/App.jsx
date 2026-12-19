import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import LandingPage from './components/LandingPage';
import AuthPages from './components/AuthPages';
import StudentDashboard from './components/dashboard/StudentDashboard';
import AdminDashboard from './components/admin/AdminDashboard';

function AppRouter() {
  const { user, profile, setProfile, loading, login, logout } = useAuth();
  const [view, setView] = useState('landing'); // 'landing' | 'login' | 'register'

  if (loading) {
    return (
      <div className="min-h-screen bg-[#E9E5D8] flex flex-col items-center justify-center gap-3 text-[#183D2F]">
        <div className="w-10 h-10 rounded-full border-4 border-[#183D2F]/20 border-t-[#183D2F] animate-spin" />
        <p className="text-sm font-bold">Loading SCHOLARAI...</p>
      </div>
    );
  }

  if (user) {
    if (user.role === 'admin') {
      return <AdminDashboard user={user} onLogout={logout} />;
    }
    return (
      <StudentDashboard
        user={user}
        profile={profile}
        setProfile={setProfile}
        onLogout={logout}
      />
    );
  }

  if (view === 'login' || view === 'register') {
    return (
      <AuthPages
        key={view}
        initialMode={view}
        onBackHome={() => setView('landing')}
      />
    );
  }

  return (
    <LandingPage
      onNavigateAuth={(mode) => setView(mode)}
      onEnterDemoDashboard={import.meta.env.DEV && import.meta.env.VITE_DEMO_MODE === 'true' ? async () => {
        try {
          await login('ananya.student@scholarai.in', 'Student@123');
        } catch {
          setView('login');
        }
      } : undefined}
    />
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRouter />
    </AuthProvider>
  );
}
