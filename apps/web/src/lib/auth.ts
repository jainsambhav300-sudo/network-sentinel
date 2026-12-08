import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBaseUrl } from "@/lib/api-base-url";

export type AuthRole = "administrator" | "analyst" | "viewer";
export type AuthUser = { id: number; username: string; role: AuthRole; is_active: boolean; created_at: string };
export type ManagedUser = AuthUser;


export async function getCurrentUser(): Promise<AuthUser | null> {
  try {
    const jar = await cookies();
    const cookie = jar.toString();
    const response = await fetch(new URL("/api/auth/me", apiBaseUrl()), {
      headers: cookie ? { cookie } : {}, cache: "no-store", signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) return null;
    return (await response.json()) as AuthUser;
  } catch { return null; }
}

export async function requireRoles(...roles: AuthRole[]): Promise<AuthUser> {
  const user = await getCurrentUser();
  if (!user) redirect("/login?expired=1");
  if (!roles.includes(user.role)) redirect("/");
  return user;
}

export async function getManagedUsers(): Promise<ManagedUser[] | null> {
  try {
    const jar = await cookies();
    const cookie = jar.toString();
    const response = await fetch(new URL("/api/users", apiBaseUrl()), {
      headers: cookie ? { cookie } : {}, cache: "no-store", signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) return null;
    const payload = (await response.json()) as { items?: ManagedUser[] };
    return Array.isArray(payload.items) ? payload.items : null;
  } catch { return null; }
}
