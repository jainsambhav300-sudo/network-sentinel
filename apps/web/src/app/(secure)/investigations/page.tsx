import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { getDashboardData } from "@/lib/dashboard";
export default async function Page() {
  await requireRoles("administrator", "analyst");
  await connection();
  const d = await getDashboardData();
  return (
    <AppShell
      activePath="/investigations"
      title="Investigations"
      description="Incident response workflows for security events."
      dashboard={d}
    >
      <section className="panel capability">
        <span className="tag amber">BACKEND CAPABILITY REQUIRED</span>
        <h2>Investigation workflows are not available</h2>
        <p>
          The API has no investigation model, persistence, assignment, notes, or
          status endpoints. No create or update action is shown.
        </p>
        <div className="count">
          Required: tenant-scoped case records, event links, and authorized
          lifecycle endpoints.
        </div>
      </section>
    </AppShell>
  );
}
