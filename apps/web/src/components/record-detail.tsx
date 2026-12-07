import Link from "next/link";
import type { SecurityRecord } from "@/lib/dashboard";
export function RecordDetail({
  record: r,
  kind,
}: {
  record: SecurityRecord;
  kind: "alert" | "event";
}) {
  const rows = [
    ["Record ID", String(r.id)],
    ["Event type", r.event_type],
    ["Timestamp", r.timestamp ?? "Not provided"],
    ["Signature", r.signature ?? "Not provided"],
    ["Severity", r.severity_label ?? "Not applicable"],
    [
      "Source",
      r.src_ip
        ? r.src_ip + (r.src_port ? ":" + r.src_port : "")
        : "Not provided",
    ],
    [
      "Destination",
      r.dest_ip
        ? r.dest_ip + (r.dest_port ? ":" + r.dest_port : "")
        : "Not provided",
    ],
    ["Protocol", r.protocol ?? "Not provided"],
  ];
  return (
    <section className="panel detail">
      <span className={`sev ${r.severity_label ?? "unknown"}`}>
        {r.severity_label ?? kind}
      </span>
      <dl>
        {rows.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <p>
        The API exposes normalized fields only; raw EVE payload is unavailable
        here.
      </p>
      <Link href={kind === "alert" ? "/alerts" : "/events"}>
        ← Back to {kind === "alert" ? "alerts" : "events"}
      </Link>
    </section>
  );
}
