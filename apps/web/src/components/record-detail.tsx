import Link from "next/link";
import type { SecurityEventDetail } from "@/lib/dashboard";

function formatTimestamp(value: string | null) {
  if (!value) return "Not provided";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid timestamp";
  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "full",
    timeStyle: "long",
    timeZone: "UTC",
  }).format(date);
}

export function RecordDetail({
  event,
  kind,
}: {
  event: SecurityEventDetail;
  kind: "alert" | "event";
}) {
  const fields: Array<[string, string | number | null | undefined]> = [
    ["Event type", event.event_type],
    ["Timestamp", formatTimestamp(event.timestamp)],
    ["Signature", event.signature],
    [
      "Severity",
      event.severity_label
        ? `${event.severity_label} (${event.severity})`
        : event.severity,
    ],
    ["Source IP", event.src_ip],
    ["Source port", event.src_port],
    ["Destination IP", event.dest_ip],
    ["Destination port", event.dest_port],
    ["Protocol", event.protocol],
    ["Flow ID", event.metadata.flow_id],
    ["Direction", event.metadata.direction],
    ["Packet source", event.metadata.packet_source],
    ["Community ID", event.metadata.community_id],
    ["Interface", event.metadata.interface],
    ["Application protocol", event.metadata.app_protocol],
    ["Alert GID", event.metadata.alert?.gid],
    ["Signature ID", event.metadata.alert?.signature_id],
    ["Rule revision", event.metadata.alert?.revision],
    ["Alert category", event.metadata.alert?.category],
    ["Alert action", event.metadata.alert?.action],
  ];

  return (
    <section className="panel detail">
      <div className="detail-heading">
        <span className={`sev ${event.severity_label ?? "unknown"}`}>
          {event.severity_label ?? (kind === "alert" ? "Unrated" : "Event")}
        </span>
        {event.is_demo && (
          <span className="demo-badge">CONTROLLED DEMO TRAFFIC</span>
        )}
        <span className="detail-id">EVENT ID {event.id}</span>
      </div>
      {event.is_demo && (
        <p className="demo-notice" role="note">
          This alert matches local test rule SID 1000001 and was generated from
          the controlled demonstration PCAP. It is not an observed customer
          incident.
        </p>
      )}
      <dl className="detail-grid">
        {fields
          .filter(
            ([, value]) =>
              value !== null && value !== undefined && value !== "",
          )
          .map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
      </dl>
      <details className="raw-event">
        <summary>Inspect raw Suricata EVE JSON</summary>
        <pre>{JSON.stringify(event.raw_event, null, 2)}</pre>
      </details>
      <Link
        className="detail-back"
        href={kind === "alert" ? "/alerts" : "/events"}
      >
        ← Back to {kind === "alert" ? "alerts" : "events"}
      </Link>
    </section>
  );
}
