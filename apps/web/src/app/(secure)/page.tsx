import { connection } from "next/server";
import Link from "next/link";
import { AppShell } from "@/components/app-shell";
import { SeverityBadge, StatusIndicator } from "@/components/ui";
import { getDashboardData } from "@/lib/dashboard";

function fmt(v: string | null) {
  if (!v) return "No events received";
  return (
    new Intl.DateTimeFormat("en-GB", {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "UTC",
    }).format(new Date(v)) + " UTC"
  );
}

export default async function Home() {
  await connection();
  const d = await getDashboardData();
  const cards = [
    ["Events processed", d?.total_events ?? 0, "Stored Suricata EVE events"],
    [
      "Alert events",
      d?.alert_count ?? 0,
      d?.demo_alert_count
        ? `Includes ${d.demo_alert_count} controlled demo detections`
        : "Stored Suricata detections",
    ],
    ["Critical alerts", d?.critical_count ?? 0, "Severity 1 detections"],
    [
      "Unique IPs observed",
      d?.unique_assets ?? 0,
      "Derived from event addresses",
    ],
  ];
  const max = Math.max(1, ...(d?.event_activity ?? []).map((x) => x.count));
  const sev = [
    ["Critical", "critical", "rose"],
    ["High", "high", "orange"],
    ["Medium", "medium", "amber"],
    ["Low", "low", "blue"],
  ] as const;
  const sourceConnected = d?.source_state === "connected";
  const postureLabel = !d
    ? "Telemetry unavailable"
    : sourceConnected
      ? "Telemetry flowing"
      : "Awaiting telemetry";
  const postureTone = !d ? "danger" : sourceConnected ? "success" : "warning";

  return (
    <AppShell
      activePath="/"
      title="Security Overview"
      description="Live view of stored network telemetry and Suricata detections."
      dashboard={d}
    >
      <div className="overview-posture" aria-label="Security posture summary">
        <div className="posture-intro">
          <p className="eyebrow">SECURITY POSTURE</p>
          <h2>{postureLabel}</h2>
          <p>
            {d
              ? sourceConnected
                ? "The tenant event store is receiving Suricata EVE JSON telemetry."
                : "No recent EVE source activity is reported by the API."
              : "The dashboard could not retrieve the tenant event store."}
          </p>
        </div>
        <div className="posture-item">
          <span>Source</span>
          <StatusIndicator
            label={d ? (sourceConnected ? "Connected" : "Waiting") : "Unavailable"}
            tone={postureTone}
          />
        </div>
        <div className="posture-item">
          <span>Critical / high</span>
          <strong>{d ? `${d.critical_count} / ${d.severity_counts.high}` : "—"}</strong>
        </div>
        <div className="posture-item">
          <span>Last event</span>
          <strong>{fmt(d?.last_event_at ?? null)}</strong>
        </div>
      </div>
      <p className="summary">
        Metrics from tenant event store · Last event: <b>{fmt(d?.last_event_at ?? null)}</b>
      </p>
      <div className="metrics">
        {cards.map(([label, value, note]) => (
          <article className="metric" key={label}>
            <span>{label}</span>
            <b>{d ? Number(value).toLocaleString() : "—"}</b>
            <small>{note}</small>
          </article>
        ))}
      </div>
      <div className="overview">
        <section className="panel">
          <h2>Event activity</h2>
          <p>Events by hour · last 24 hours UTC</p>
          <div className="chart" aria-label="Hourly event activity">
            {(d?.event_activity ?? []).map((x) => (
              <span
                key={x.hour}
                title={`${x.hour}: ${x.count} events`}
                style={{ height: x.count ? `${Math.max(4, (x.count / max) * 100)}%` : "0%" }}
              />
            ))}
            {(!d || d.event_activity.every((x) => x.count === 0)) && (
              <em>{d ? "No events in this period" : "Event data unavailable"}</em>
            )}
          </div>
          <div className="axis">
            <span>24 hours ago</span><span>UTC</span><span>Now</span>
          </div>
        </section>
        <section className="panel">
          <div className="panel-title">
            <div><h2>Alert severity</h2><p>Stored Suricata alerts</p></div>
            <Link href="/alerts">View alerts →</Link>
          </div>
          {sev.map(([label, key, color]) => {
            const n = d?.severity_counts[key] ?? 0;
            const total = d?.alert_count ?? 0;
            return (
              <div className="severity-row" key={key}>
                <div><span>{label}</span><b>{d ? n : "—"}</b></div>
                <div className="track"><i className={color} style={{ width: total ? `${(n / total) * 100}%` : "0%" }} /></div>
              </div>
            );
          })}
        </section>
      </div>
      <section className="panel recent">
        <div className="panel-title">
          <div><h2>Recent security alerts</h2><p>Latest alert records received from Suricata</p></div>
          <Link href="/alerts">All alerts →</Link>
        </div>
        {d?.alerts.length ? (
          <div>
            {d.alerts.slice(0, 5).map((a) => (
              <Link className="alert-row" href={`/alerts/${a.id}`} key={a.id}>
                <SeverityBadge severity={a.severity_label} />
                {a.is_demo && <span className="demo-badge">DEMO</span>}
                <strong>{a.signature ?? "Suricata alert"}<small>{a.src_ip ?? "—"} → {a.dest_ip ?? "—"}</small></strong>
                <time>{fmt(a.timestamp)}</time>→
              </Link>
            ))}
          </div>
        ) : <p className="empty">No alert events ingested yet.</p>}
      </section>
      <p className="overview-links"><span>Suricata EVE JSON · tenant scoped</span><Link href="/events">Explore events →</Link></p>
    </AppShell>
  );
}
