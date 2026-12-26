"use client";

import * as React from "react";
import { apiFetch, getStoredToken, setStoredToken } from "@/lib/api";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: "user" | "admin";
  is_active: boolean;
  email_verified: boolean;
  candidate_type: "fresher" | "experienced";
  phone: string;
  current_city: string;
  education: Record<string, string>;
  skills: string[];
  experience_years: number;
  experience_entries: Array<Record<string, string>>;
  preferred_roles: string[];
  preferred_locations: string[];
  work_mode_pref: "any" | "remote" | "hybrid" | "onsite";
  expected_salary_min_inr: number | null;
  expected_salary_max_inr: number | null;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  onboarding_completed: boolean;
  profile_completion_pct: number;
  data_processing_consent: boolean;
  analytics_consent: boolean;
  marketing_emails_consent: boolean;
  created_at: string;
}

export interface BillingSummary {
  plan_code: string;
  plan_name: string;
  period_ym: string;
  limits: Record<string, number>;
  usage: Record<string, number>;
}

interface AuthContextValue {
  user: UserProfile | null;
  billing: BillingSummary | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<UserProfile>;
  register: (
    email: string,
    password: string,
    fullName: string,
    consent: boolean
  ) => Promise<{ user: UserProfile; devVerificationToken?: string }>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = React.createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = React.useState<UserProfile | null>(null);
  const [billing, setBilling] = React.useState<BillingSummary | null>(null);
  const [loading, setLoading] = React.useState(true);

  const refreshMe = React.useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setBilling(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiFetch<{ user: UserProfile; billing: BillingSummary }>(
        "/auth/me"
      );
      setUser(data.user);
      setBilling(data.billing);
    } catch {
      setStoredToken(null);
      setUser(null);
      setBilling(null);
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void refreshMe();
  }, [refreshMe]);

  const login = React.useCallback(async (email: string, password: string) => {
    const data = await apiFetch<{ access_token: string; user: UserProfile }>(
      "/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    );
    setStoredToken(data.access_token);
    setUser(data.user);
    await refreshMe();
    return data.user;
  }, [refreshMe]);

  const register = React.useCallback(
    async (
      email: string,
      password: string,
      fullName: string,
      consent: boolean
    ) => {
      const data = await apiFetch<{
        access_token: string;
        user: UserProfile;
        dev_verification_token?: string;
      }>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          full_name: fullName,
          data_processing_consent: consent,
        }),
      });
      setStoredToken(data.access_token);
      setUser(data.user);
      await refreshMe();
      return {
        user: data.user,
        devVerificationToken: data.dev_verification_token,
      };
    },
    [refreshMe]
  );

  const logout = React.useCallback(async () => {
    try {
      if (getStoredToken()) {
        await apiFetch("/auth/logout", { method: "POST" });
      }
    } catch {
      // Clear local session regardless of network failure
    } finally {
      setStoredToken(null);
      setUser(null);
      setBilling(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, billing, loading, login, register, logout, refreshMe }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = React.useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
