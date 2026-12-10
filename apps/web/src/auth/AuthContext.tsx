/** Authentication + profile state (local backend sessions or Supabase Auth). */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { ApiError, request, tokenStore } from "../api/client";
import type {
  Language,
  Preferences,
  ProfileResponse,
  SavedFact,
  Session,
  UserAccount,
} from "../../../../shared/contracts";

const SUPABASE_URL = (import.meta.env.VITE_SUPABASE_URL as string | undefined) || "";
const SUPABASE_ANON_KEY = (import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined) || "";

export const supabase: SupabaseClient | null =
  SUPABASE_URL && SUPABASE_ANON_KEY ? createClient(SUPABASE_URL, SUPABASE_ANON_KEY) : null;

export const authBackend = supabase ? "supabase" : "local";

type Status = "loading" | "signed-out" | "signed-in";

interface AuthContextValue {
  status: Status;
  user: UserAccount | null;
  preferences: Preferences | null;
  facts: SavedFact[];
  demoUser: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (input: {
    email: string;
    password: string;
    fullName: string;
    language: Language;
  }) => Promise<{ needsEmailConfirmation: boolean }>;
  signInDemo: (language?: Language) => Promise<void>;
  signOut: () => void;
  refresh: () => Promise<void>;
  reloadFacts: () => Promise<void>;
  savePreferences: (patch: Partial<Preferences>) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>("loading");
  const [user, setUser] = useState<UserAccount | null>(null);
  const [preferences, setPreferences] = useState<Preferences | null>(null);
  const [facts, setFacts] = useState<SavedFact[]>([]);
  const [demoUser, setDemoUser] = useState<boolean>(tokenStore.demoUser());

  const loadProfile = useCallback(async () => {
    const profile = await request<ProfileResponse>("/v1/profile");
    setUser(profile.user);
    setPreferences(profile.preferences);
    setFacts(profile.facts);
    setStatus("signed-in");
    applyAccessibility(profile.preferences);
  }, []);

  const signOut = useCallback(() => {
    tokenStore.clear();
    if (supabase) void supabase.auth.signOut();
    setUser(null);
    setPreferences(null);
    setFacts([]);
    setDemoUser(false);
    setStatus("signed-out");
    document.documentElement.removeAttribute("data-ee-font");
    document.documentElement.removeAttribute("data-ee-contrast");
    document.documentElement.removeAttribute("data-ee-motion");
  }, []);

  useEffect(() => {
    const onUnauthorized = () => signOut();
    window.addEventListener("elderease:unauthorized", onUnauthorized);
    return () => window.removeEventListener("elderease:unauthorized", onUnauthorized);
  }, [signOut]);

  useEffect(() => {
    let cancelled = false;
    const boot = async () => {
      try {
        if (supabase) {
          const { data } = await supabase.auth.getSession();
          const token = data.session?.access_token;
          if (token) {
            tokenStore.set(token, false);
            await loadProfile();
            return;
          }
        } else if (tokenStore.get()) {
          await loadProfile();
          return;
        }
      } catch {
        tokenStore.clear();
      }
      if (!cancelled) setStatus("signed-out");
    };
    void boot();
    return () => {
      cancelled = true;
    };
  }, [loadProfile]);

  useEffect(() => {
    if (!supabase) return;
    const { data } = supabase.auth.onAuthStateChange(async (_event, session) => {
      if (session?.access_token) {
        tokenStore.set(session.access_token, false);
        try {
          await loadProfile();
        } catch {
          setStatus("signed-out");
        }
      }
    });
    return () => data.subscription.unsubscribe();
  }, [loadProfile]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      if (supabase) {
        const { data, error } = await supabase.auth.signInWithPassword({ email, password });
        if (error || !data.session) {
          throw new ApiError(401, error?.message || "Sign-in failed. Check your email and password.");
        }
        tokenStore.set(data.session.access_token, false);
        setDemoUser(false);
        await loadProfile();
        return;
      }
      const session = await request<Session>("/v1/auth/login", {
        method: "POST",
        json: { email, password },
      });
      tokenStore.set(session.access_token, session.demo_user);
      setDemoUser(session.demo_user);
      await loadProfile();
    },
    [loadProfile]
  );

  const signUp = useCallback(
    async (input: {
      email: string;
      password: string;
      fullName: string;
      language: Language;
    }): Promise<{ needsEmailConfirmation: boolean }> => {
      if (supabase) {
        const { data, error } = await supabase.auth.signUp({
          email: input.email,
          password: input.password,
          options: { data: { full_name: input.fullName, preferred_language: input.language } },
        });
        if (error) throw new ApiError(400, error.message);
        if (!data.session) return { needsEmailConfirmation: true };
        tokenStore.set(data.session.access_token, false);
        await loadProfile();
        await request("/v1/profile/preferences", {
          method: "PUT",
          json: { language: input.language },
        });
        await loadProfile();
        return { needsEmailConfirmation: false };
      }
      const session = await request<Session>("/v1/auth/register", {
        method: "POST",
        json: {
          email: input.email,
          password: input.password,
          full_name: input.fullName,
          preferred_language: input.language,
        },
      });
      tokenStore.set(session.access_token, false);
      setDemoUser(false);
      await loadProfile();
      return { needsEmailConfirmation: false };
    },
    [loadProfile]
  );

  const signInDemo = useCallback(
    async (language: Language = "en") => {
      const session = await request<Session>("/v1/auth/demo", {
        method: "POST",
        json: { language },
      });
      tokenStore.set(session.access_token, true);
      setDemoUser(true);
      await loadProfile();
    },
    [loadProfile]
  );

  const reloadFacts = useCallback(async () => {
    const factsResponse = await request<SavedFact[]>("/v1/profile/facts");
    setFacts(factsResponse);
  }, []);

  const savePreferences = useCallback(
    async (patch: Partial<Preferences>) => {
      const updated = await request<Preferences>("/v1/profile/preferences", {
        method: "PUT",
        json: patch,
      });
      setPreferences(updated);
      applyAccessibility(updated);
      setUser((current) =>
        current ? { ...current, preferred_language: updated.language } : current
      );
    },
    []
  );

  const refresh = useCallback(async () => {
    await loadProfile();
  }, [loadProfile]);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      preferences,
      facts,
      demoUser,
      signIn,
      signUp,
      signInDemo,
      signOut,
      refresh,
      reloadFacts,
      savePreferences,
    }),
    [
      status,
      user,
      preferences,
      facts,
      demoUser,
      signIn,
      signUp,
      signInDemo,
      signOut,
      refresh,
      reloadFacts,
      savePreferences,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

function applyAccessibility(preferences: Preferences): void {
  const root = document.documentElement;
  root.dataset.eeFont = preferences.font_scale;
  if (preferences.high_contrast) root.dataset.eeContrast = "high";
  else root.removeAttribute("data-ee-contrast");
  if (preferences.reduce_motion) root.dataset.eeMotion = "reduced";
  else root.removeAttribute("data-ee-motion");
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
