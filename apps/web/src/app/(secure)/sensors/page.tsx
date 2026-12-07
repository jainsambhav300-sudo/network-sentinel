import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { getDashboardData } from "@/lib/dashboard";

function formatTimestamp(value: string | null) {
  if (!value) return "No timestamp available";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid timestamp";
  return (
    new Intl.DateTimeFormat("en-GB", {
      dateStyle: "medium",
      timeStyle: "medium",
      timeZone: "UTC",
    }).format(date) + " UTC"
  );
}

export default async function Page() {
  await requireRoles("administrator", "analyst");
  await connection();
  const dashboard = await getDashboardData();
  const sourcePresent = dashboard?.source_state === "connected";
  const sourceState =
    dashboard === null
      ? "SOURCE STATUS UNAVAILABLE"
      : sourcePresent
        ? "EVE FILE PRESENT"
        : "WAITING FOR EVE FILE";

  return (
    <AppShell
      activePath="/sensors"
      title="Sensors"
      description="Telemetry source visibility reported by the API."
      dashboard={dashboard}
    >
      <section className="panel capability">
        <span
          className={`tag ${dashboard === null ? "" : sourcePresent ? "green" : "amber"}`}
        >
          {sourceState}
        </span>
        <h2>Local EVE source</h2>
        <p>
          Configured Suricata event file · tenant{" "}
          {dashboard?.tenant_id ?? "unavailable"}
        </p>
        <div className="count">
          Last stored event: {formatTimestamp(dashboard?.last_event_at ?? null)}
        </div>
      </section>
      <p className="notice">
        <b>Sensor health is not exposed.</b> The API reports file presence only;
        it does not report process health, heartbeat, or ingestion lag.
      </p>
    </AppShell>
  );
}
