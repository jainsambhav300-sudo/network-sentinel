import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { UsersManager } from "@/components/users-manager";
import { getManagedUsers, requireRoles } from "@/lib/auth";
import { getDashboardData } from "@/lib/dashboard";

export default async function UsersPage() {
  await requireRoles("administrator");
  await connection();
  const [dashboard, users] = await Promise.all([getDashboardData(), getManagedUsers()]);
  return (
    <AppShell
      activePath="/users"
      title="User Administration"
      description="Create accounts, assign the least required role, and disable access."
      dashboard={dashboard}
    >
      {users === null ? (
        <p className="error" role="alert">Accounts could not be loaded from the API.</p>
      ) : (
        <UsersManager initialUsers={users} />
      )}
      <p className="notice">The last active administrator cannot be disabled or demoted. System-wide configuration controls are not implemented.</p>
    </AppShell>
  );
}
