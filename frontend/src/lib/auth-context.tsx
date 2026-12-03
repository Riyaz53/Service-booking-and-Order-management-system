"use client";

// Keeps track of who is logged in, for the whole app.
// Any component can call useAuth() to get the user, login() or logout().

import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { authApi, tokenStorage } from "@/lib/api";
import type { User } from "@/types";

type AuthContextValue = {
  user: User | null;
  loading: boolean; // true while we check the saved token on first load
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    tokenStorage.clear();
    setUser(null);
  }, []);

  // On first load: if a token was saved, ask the backend who it belongs to
  useEffect(() => {
    const check = tokenStorage.get()
      ? authApi
          .me()
          .then(setUser)
          .catch(() => tokenStorage.clear()) // token expired or invalid
      : Promise.resolve(); // no saved token, nothing to check
    check.finally(() => setLoading(false));
  }, []);

  // api.ts fires this event when any request gets a 401
  useEffect(() => {
    window.addEventListener("auth:logout", logout);
    return () => window.removeEventListener("auth:logout", logout);
  }, [logout]);

  const login = async (email: string, password: string) => {
    const { access_token } = await authApi.login(email, password);
    tokenStorage.set(access_token);
    const me = await authApi.me();
    setUser(me);
    return me;
  };

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}

// Where each role lands after login
export function homeFor(user: User | null) {
  if (!user) return "/login";
  return user.role === "ADMIN" ? "/admin" : "/dashboard";
}
