import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { RecordsTable } from "@/components/records-table";
import { getDashboardData, getSecurityEvents } from "@/lib/dashboard";
export default async function Page() {
  await requireRoles("administrator", "analyst");
  await connection();
  const [d, e] = await Promise.all([getDashboardData(), getSecurityEvents()]);
  return (
    <AppShell
      activePath="/events"
      title="Event Explorer"
      description="Search and inspect persisted Suricata EVE records."
      dashboard={d}
    >
      <p className="summary">
        <b>{e?.length ?? "—"}</b> events · Search and filters apply to records
        returned by the API.
      </p>
      {e === null ? (
        <p className="error" role="alert">
          Events could not be loaded.
        </p>
      ) : (
        <RecordsTable records={e} mode="events" />
      )}
    </AppShell>
  );
}
