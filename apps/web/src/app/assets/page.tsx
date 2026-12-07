import { connection } from "next/server";
import { AppShell } from "@/components/app-shell";
import { getDashboardData } from "@/lib/dashboard";
export default async function Page() {
  await connection();
  const d = await getDashboardData();
  return (
    <AppShell
      activePath="/assets"
      title="Network Assets"
      description="Observed addresses and asset inventory."
      dashboard={d}
    >
      <section className="panel capability">
        <span className="tag">NOT AVAILABLE</span>
        <h2>Asset inventory is not implemented</h2>
        <p>
          The API exposes only a derived unique IP count. It has no asset
          records, ownership, identity, or discovery history.
        </p>
        {d && (
          <div className="count">
            <b>{d.unique_assets}</b> unique IP addresses observed in stored
            events
          </div>
        )}
      </section>
    </AppShell>
  );
}
