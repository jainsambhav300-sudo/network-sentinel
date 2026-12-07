import { connection } from "next/server";
import { getDashboardData, type DashboardAlert } from "@/lib/dashboard";

const severityStyles: Record<string, string> = {
  critical: "bg-rose-500/10 text-rose-400 border-rose-500/20",
  high: "bg-orange-500/10 text-orange-400 border-orange-500/20",
  medium: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  low: "bg-sky-500/10 text-sky-400 border-sky-500/20",
};

function Severity({ value }: { value: string | null }) {
  const label = value ?? "UNRATED";
  const style = severityStyles[label] ?? "bg-slate-500/10 text-slate-400 border-slate-500/20";
  return (
    <span className={`rounded-md border px-2 py-1 text-[10px] font-bold tracking-wider ${style}`}>
      {label.toUpperCase()}
    </span>
  );
}

function formatTime(value: string | null) {
  if (!value) return "-w^~)-t";
  return new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatHour(value: string) {
  return new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatAddress(address: string | null, port: number | null) {
  if (!address) return +-u----T";
  return port ? `${address}:${port}` : address;
}

function AlertRow({ alert }: { alert: DashboardAlert }) {
  return (
    <tr className="transition-colors hover:bg-white/[0.025]">
      <td className="px-5 py-4"><Severity value={alert.severity_label} /></td>
      <td className="px-5 py-4 font-medium text-slate-200">{alert.signature ?? "Suricata alert"}</td>
      <td className="px-5 py-4 font-mono text-slate-400">{formatAddress(alert.src_ip, alert.src_port)}</td>
      <td className="px-5 py-4 font-mono text-slate-400">{formatAddress(alert.dest_ip, alert.dest_port)}</td>
      <td className="px-5 py-4 text-slate-500">{formatTime(alert.timestamp)} UTC</td>
      <td className="px-5 py-4 text-slate-400">New</td>
    </tr>
  );
}

export default async function Home() {
  await connection();
  const dashboard = await getDashboardData();
  const isAvailable = dashboard !== null;
  const sourceConnected = dashboard?.source_state === "connected";
  const metrics = [
    {
      label: "Events processed",
      value: dashboard?.total_events ?? 0,
      note: "Stored Suricata EVE events",
      color: "text-cyan-400",
    },
    {
      label: "Alert events",
      value: dashboard?.alert_count ?? 0,
      note: "Suricata alert records",
      color: "text-amber-400",
    },
    {
      label: "Critical alerts",
      value: dashboard?.critical_count ?? 0,
      note: "Severity 1 detections",
      color: "text-rose-400",
    },
    {
      label: "Network assets",
      value: dashboard?.unique_assets ?? 0,
      note: "Unique source and destination IPs",
      color: "text-emerald-400",
    },
  ];
  const activity = dashboard?.event_activity ?? [];
  const maxActivity = Math.max(1, ...activity.map((bucket) => bucket.count));
  const severityRows = [
    ["Critical", dashboard?.severity_counts.critical ?? 0, "bg-rose-400"],
    ["High", dashboard?.severity_counts.high ?? 0, "bg-orange-400"],
    ["Medium", dashboard?.severity_counts.medium ?? 0, "bg-amber-400"],
    ["Low", dashboard?.severity_counts.low ?? 0, "bg-sky-400"],
  ] as const;
  const alerts = dashboard?.alerts ?? [];

  return (
    <main className="min-h-screen bg-[#080d18] text-slate-200">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-white/[0.07] bg-[#0b1220] lg:flex lg:flex-col">
          <div className="flex h-20 items-center gap-3 border-b border-white/[0.07] px-6">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400/10 text-xl font-black text-cyan-400">N</div>
            <div>
              <div className="text-base font-bold tracking-wide text-white">NETWORK<span className="text-cyan-400"> SENTINEL</span></div>
              <div className="text-[10px] tracking-[0.2em] text-slate-500">SECURITY OPERATIONS</div>
            </div>
          </div>

          <div className="px-4 py-6">
            <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.2em] text-slate-600">Workspace</p>
            <nav className="space-y-1" aria-label="Workspace">
              <div className="flex items-center gap-3 rounded-lg border border-cyan-400/10 bg-cyan-400/10 px-3 py-3 text-sm font-semibold text-cyan-300">
                <span className="w-5 text-center text-lg" aria-hidden="true";-u----f</span>Dashboard
              </div>
              <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-500">
                <span className="w-5 text-center text-lg" aria-hidden="true";-u----I</span>Security Alerts
              </div>
              <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-500">
                <span className="w-5 text-center text-lg" aria-hidden="true";-u----K</span>Event Explorer
              </div>
              <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-500">
                <span className="w-5 text-center text-lg" aria-hidden="true">--y--y-</span>Network Assets
              </div>
              <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-500">
                <span className="w-5 text-center text-lg" aria-hidden="true">-w^~)-u</span>Sensors
              </div>
              <div className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-500">
                <span className="w-5 text-center text-lg" aria-hidden="true">--y--y-</span>Investigations
              </div>
            </nav>
          </div>

          <div className="mt-auto border-t border-white/[0.07] p-5">
            <div className="mb-3 flex items-center justify-between text-xs">
              <span className="text-slate-400">Suricata sensor</span>
              <span className={sourceConnected ? "text-emerald-400" : "text-amber-300"}>
                {sourceConnected ? "Connected" : "Awaiting EVE data"}
              </span>
            </div>
            <p className="text-[10px] text-slate-600">Local demo - Tenant {dashboard?.tenant_id ?? "unavailable"}</p>
          </div>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="flex min-h-20 flex-wrap items-center justify-between gap-4 border-b border-white/[0.07] px-5 py-4 md:px-8">
            <div>
              <div className="text-xs text-slate-500">Security Operations / Overview</div>
              <h1 className="mt-1 text-xl font-semibold text-white">Security Dashboard</h1>
            </div>
            <div className="flex items-center gap-3">
              <span className={`rounded-lg border px-3 py-2 text-[11px] font-semibold ${isAvailable ? "border-cyan-400/20 bg-cyan-400/10 text-cyan-300" : "border-rose-400/20 bg-rose-400/10 text-rose-300"}`}>
                {isAvailable ? "LIVE TELEMETRY" : "API OFFLINE"}
              </span>
              <div className="hidden items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-400 sm:flex">
                <span className={`h-2 w-2 rounded-full ${isAvailable ? "bg-emerald-400" : "bg-rose-400"}`} />
                Local environment
              </div>
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-slate-800 text-xs font-bold text-cyan-300">NS</div>
            </div>
          </header>

          <div className="space-y-7 p-5 md:p-8">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold text-white">Environment overview</h2>
                <p className="mt-1 text-xs text-slate-500">Counts and detections from the local Suricata EVE stream.</p>
              </div>
              <span className="text-xs text-slate-500">
                {dashboard?.last_event_at ? `Last event ${formatTime(dashboard.last_event_at)} UTC` : "No events received"}
              </span>
            </div>

            {!isAvailable && (
              <div role="status" className="rounded-xl border border-rose-400/20 bg-rose-400/5 px-5 py-4 text-sm text-rose-200">
                The API is unavailable. Start the local demo with <code>./scripts/run-demo.sh</code> to load telemetry.
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {metrics.map((metric) => (
                <div key={metric.label} className="rounded-xl border border-white/[0.08] bg-[#101a2b] p-5">
                  <p className="text-xs font-medium text-slate-400">{metric.label}</p>
                  <div className="mt-4 flex items-end justify-between">
                    <p className="text-3xl font-semibold tracking-tight text-white">{metric.value.toLocaleString("en-US")}</p>
                    <span className={`text-xs font-semibold ${metric.color}`}>{isAvailable ? "LIVE" : "-w^~)-t"}</span>
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">{metric.note}</p>
                </div>
              ))}
            </div>

            <div className="grid gap-5 xl:grid-cols-[1.65fr_1fr]">
              <div className="rounded-xl border border-white/[0.08] bg-[#101a2b] p-5">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-white">Network event activity</h3>
                    <p className="mt-1 text-xs text-slate-500">Events stored per hour - last 24 hours (UTC)</p>
                  </div>
                  <span className="rounded-md border border-white/10 px-2 py-1 text-[10px] text-slate-400">24 HOURS</span>
                </div>
                <div className="relative mt-8 flex h-44 items-end gap-1.5 border-b border-l border-white/[0.08] px-2">
                  {activity.map((bucket) => (
                    <div key={bucket.hour} className="group relative flex h-full flex-1 items-end" title={`${formatHour(bucket.hour)} UTC: ${bucket.count} events`}>
                      <div
                        style={{ height: bucket.count ? `${Math.max(4, (bucket.count / maxActivity) * 100)}%` : "0%" }}
                        className="w-full rounded-t-sm bg-cyan-400/60 transition-colors group-hover:bg-cyan-300"
                      />
                    </div>
                  ))}
                  {isAvailable && activity.every((bucket) => bucket.count === 0) && (
                    <p className="absolute inset-0 grid place-items-center text-xs text-slate-500">No events in the last 24 hours</p>
                  )}
                </div>
                <div className="mt-3 flex justify-between text-[10px] text-slate-600">
                  <span>Oldest</span><span>UTC</span><span>Now</span>
                </div>
              </div>

              <div className="rounded-xl border border-white/[0.08] bg-[#101a2b] p-5">
                <h3 className="font-semibold text-white">Alert severity</h3>
                <p className="mt-1 text-xs text-slate-500">Suricata severity counts</p>
                <div className="mt-7 space-y-5">
                  {severityRows.map(([label, count, color]) => {
                    const total = dashboard?.alert_count ?? 0;
                    const width = total > 0 ? (count / total) * 100 : 0;
                    return (
                      <div key={label}>
                        <div className="mb-2 flex justify-between text-xs">
                          <span className="text-slate-300">{label}</span>
                          <span className="text-slate-400">{count} alerts</span>
                        </div>
                        <div className="h-2 rounded-full bg-slate-800">
                          <div className={`h-2 rounded-full ${color}`} style={{ width: `${width}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            <div className="overflow-hidden rounded-xl border border-white/[0.08] bg-[#101a2b]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] px-5 py-4">
                <div>
                  <h3 className="font-semibold text-white">Recent security alerts</h3>
                  <p className="mt-1 text-xs text-slate-500">Latest alert events recorded by Suricata</p>
                </div>
                <span className="text-xs text-slate-400">{alerts.length} shown</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-xs">
                  <thead className="bg-white/[0.02] text-[10px] uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-5 py-4 font-semibold">Severity</th>
                      <th className="px-5 py-4 font-semibold">Detection</th>
                      <th className="px-5 py-4 font-semibold">Source IP</th>
                      <th className="px-5 py-4 font-semibold">Destination IP</th>
                      <th className="px-5 py-4 font-semibold">Time</th>
                      <th className="px-5 py-4 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.05]">
                    {alerts.length ? alerts.map((alert) => <AlertRow key={alert.id} alert={alert} />) : (
                      <tr><td colSpan={6} className="px-5 py-10 text-center text-slate-500">No alert events have been ingested yet.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <footer className="flex flex-wrap justify-between gap-2 border-t border-white/[0.07] pt-5 text-[10px] text-slate-600">
              <span>NETWORK SENTINEL - LOCAL DEVELOPMENT BUILD</span>
              <span>{dashboard ? "PostgreSQL event store - Demo tenant" : "Telemetry service unavailable"}</span>
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
