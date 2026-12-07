import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { RecordsTable } from "@/components/records-table";
import { getDashboardData, getSecurityEvents } from "@/lib/dashboard";
export default async function Page() {
  await connection();
  const [d, e] = await Promise.all([getDashboardData(), getSecurityEvents()]);
  const alerts = e?.filter((x) => x.event_type === "alert") ?? [];
  return (
    <AppShell
      activePath="/alerts"
      title="Security Alerts"
      description="Review and filter stored Suricata detections."
      dashboard={d}
    >
      <p className="summary">
        <b>{alerts.length}</b> alert records · Status updates are not supported
        by the API.
      </p>
      {e === null ? (
        <p className="error" role="alert">
          Alert records could not be loaded.
        </p>
      ) : (
        <RecordsTable records={alerts} mode="alerts" />
      )}
    </AppShell>
  );
}
