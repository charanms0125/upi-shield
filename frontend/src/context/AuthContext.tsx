import React, { createContext, useContext, useEffect, useState } from 'react';
import { User } from '../types';
import { authApi } from '../services/api';

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: (email: string, pass: string) => Promise<User>;
  register: (payload: { email: string; password: string; full_name?: string; phone_number?: string }) => Promise<User>;
  setSession: (token: string, user: User) => void;
  updateUserState: (user: User) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('upishield_token'));
  const [loading, setLoading] = useState<boolean>(true);

  const clearLocalSession = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('upishield_token');
    localStorage.removeItem('upishield_user');
  };

  useEffect(() => {
    const savedToken = localStorage.getItem('upishield_token');
    if (!savedToken) {
      setLoading(false);
      return;
    }
    authApi
      .getMe()
      .then((me) => {
        setUser(me);
        localStorage.setItem('upishield_user', JSON.stringify(me));
      })
      .catch(() => {
        // Clear stale or invalid sessions honestly — never fake authentication
        clearLocalSession();
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => clearLocalSession();
    window.addEventListener('upishield:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('upishield:unauthorized', handleUnauthorized);
  }, []);

  const setSession = (newToken: string, newUser: User) => {
    setToken(newToken);
    setUser(newUser);
    localStorage.setItem('upishield_token', newToken);
    localStorage.setItem('upishield_user', JSON.stringify(newUser));
  };

  const login = async (email: string, pass: string): Promise<User> => {
    const data = await authApi.loginJson(email.trim().toLowerCase(), pass);
    setSession(data.access_token, data.user);
    return data.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name?: string;
    phone_number?: string;
  }): Promise<User> => {
    const data = await authApi.register(payload);
    setSession(data.access_token, data.user);
    return data.user;
  };

  const updateUserState = (nextUser: User) => {
    setUser(nextUser);
    localStorage.setItem('upishield_user', JSON.stringify(nextUser));
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // Server may be unreachable; still clear local session cleanly
    } finally {
      clearLocalSession();
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        isAdmin: user?.role === 'admin',
        login,
        register,
        setSession,
        updateUserState,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within an AuthProvider');
  return context;
};
