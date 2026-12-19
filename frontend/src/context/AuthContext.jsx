import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI, profileAPI } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = localStorage.getItem('scholarai_token');
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const me = await authAPI.me();
      setUser(me);
      if (me.role === 'student') {
        const prof = await profileAPI.get();
        setProfile(prof);
      }
    } catch {
      localStorage.removeItem('scholarai_token');
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  const login = async (email, password) => {
    const res = await authAPI.login({ email, password });
    localStorage.setItem('scholarai_token', res.access_token);
    setUser(res.user);
    if (res.user.role === 'student') {
      const prof = await profileAPI.get();
      setProfile(prof);
    } else {
      setProfile(null);
    }
    return res.user;
  };

  const register = async (formData) => {
    const res = await authAPI.register(formData);
    localStorage.setItem('scholarai_token', res.access_token);
    setUser(res.user);
    if (res.user.role === 'student') {
      const prof = await profileAPI.get();
      setProfile(prof);
    }
    return res.user;
  };

  const refreshProfile = async () => {
    if (user?.role === 'student') {
      const prof = await profileAPI.get();
      setProfile(prof);
      return prof;
    }
    return null;
  };

  const logout = () => {
    localStorage.removeItem('scholarai_token');
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        setProfile,
        loading,
        login,
        register,
        logout,
        refreshProfile,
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
