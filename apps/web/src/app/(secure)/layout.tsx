import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { AuthProvider } from "@/components/auth-provider";
import { getCurrentUser } from "@/lib/auth";

export default async function AuthenticatedLayout({ children }: { children: ReactNode }) {
  const user = await getCurrentUser();
  if (!user) redirect("/login?expired=1");
  return <AuthProvider user={user}>{children}</AuthProvider>;
}
