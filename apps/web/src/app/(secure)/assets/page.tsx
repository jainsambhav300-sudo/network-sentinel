import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { getDashboardData } from "@/lib/dashboard";

export default async function Page() {
  await requireRoles("administrator", "analyst");
  await connection();
  const dashboard = await getDashboardData();

  return (
    <AppShell
      activePath="/assets"
      title="Network Assets"
      description="Observed network addresses and asset inventory."
      dashboard={dashboard}
    >
      <section className="panel capability">
        <span className="tag">INVENTORY NOT AVAILABLE</span>
        <h2>Asset inventory is not implemented</h2>
        <p>
          The API exposes a derived unique IP count only. It has no asset
          records, ownership, identity, or discovery history.
        </p>
        {dashboard && (
          <div className="count">
            <b>{dashboard.unique_assets.toLocaleString()}</b>
            unique IP addresses observed in stored events
            {dashboard.demo_alert_count > 0 && (
              <small>
                This count also includes addresses from controlled test
                detections.
              </small>
            )}
          </div>
        )}
      </section>
    </AppShell>
  );
}
