import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { RecordsTable } from "@/components/records-table";
import { getDashboardData, getSecurityEvents } from "@/lib/dashboard";
export default async function Page() {
  await requireRoles("administrator", "analyst");
  await connection();
  const [d, e] = await Promise.all([getDashboardData(), getSecurityEvents()]);
  const alerts = e?.filter((x) => x.event_type === "alert") ?? [];
  const demoAlerts = alerts.filter((alert) => alert.is_demo).length;
  return (
    <AppShell
      activePath="/alerts"
      title="Security Alerts"
      description="Review and filter stored Suricata detections."
      dashboard={d}
    >
      <div className="section-summary">
        <div>
          <strong>{e === null ? "—" : alerts.length.toLocaleString()}</strong>
          <span>alerts in latest API result</span>
        </div>
        <p>
          Detection details come from EVE JSON. Alert status updates are not
          supported by the API.
        </p>
      </div>
      {demoAlerts > 0 && (
        <div className="demo-notice" role="note">
          <strong>Controlled demonstration traffic</strong>
          <span>
            {demoAlerts} alert{demoAlerts === 1 ? "" : "s"} in this result match
            local test rule SID 1000001 and were generated from the controlled
            demonstration PCAP. They are not customer incidents.
          </span>
        </div>
      )}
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
