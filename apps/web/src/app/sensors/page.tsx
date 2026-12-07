import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { getDashboardData } from "@/lib/dashboard";
export default async function Page() {
  await connection();
  const d = await getDashboardData(),
    present = d?.source_state === "connected";
  return (
    <AppShell
      activePath="/sensors"
      title="Sensors"
      description="Telemetry source visibility reported by the API."
      dashboard={d}
    >
      <section className="panel capability">
        <span className={`tag ${present ? "green" : "amber"}`}>
          {present ? "EVE FILE PRESENT" : "WAITING FOR EVE FILE"}
        </span>
        <h2>Local EVE source</h2>
        <p>
          Configured Suricata event file · tenant{" "}
          {d?.tenant_id ?? "unavailable"}
        </p>
        <div className="count">
          Last stored event: {d?.last_event_at ?? "No timestamp available"}
        </div>
      </section>
      <p className="notice">
        <b>Sensor health is not exposed.</b> The API reports file existence
        only; it has no sensor registry, process health, heartbeat, or ingestion
        lag.
      </p>
    </AppShell>
  );
}
