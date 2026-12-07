"use client";

import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import type { AuthUser } from "@/lib/auth";

const AuthContext = createContext<AuthUser | null>(null);

export function AuthProvider({ user, children }: { user: AuthUser; children: ReactNode }) {
  const router = useRouter();
  useEffect(() => {
    let active = true;
    const checkSession = async () => {
      try {
        const response = await fetch("/api/backend/auth/me", { cache: "no-store" });
        if (active && response.status === 401) {
          router.replace("/login?expired=1");
          router.refresh();
        }
      } catch { /* A transient network failure does not invalidate the server session. */ }
    };
    const timer = window.setInterval(checkSession, 60_000);
    return () => { active = false; window.clearInterval(timer); };
  }, [router]);
  return <AuthContext.Provider value={user}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthUser {
  const user = useContext(AuthContext);
  if (!user) throw new Error("authenticated route rendered without a user");
  return user;
}
