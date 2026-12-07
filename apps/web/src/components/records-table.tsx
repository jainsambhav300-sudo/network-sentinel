"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import type { SecurityRecord } from "@/lib/dashboard";
export function RecordsTable({
  records,
  mode,
}: {
  records: SecurityRecord[];
  mode: "alerts" | "events";
}) {
  const [q, setQ] = useState(""),
    [severity, setSeverity] = useState("all"),
    [type, setType] = useState("all"),
    [page, setPage] = useState(1),
    size = 5;
  const types = useMemo(
    () => [...new Set(records.map((x) => x.event_type))].sort(),
    [records],
  );
  const list = records.filter(
    (x) =>
      [
        x.signature,
        x.src_ip,
        x.dest_ip,
        x.protocol,
        x.event_type,
        x.severity_label,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()) &&
      (mode !== "alerts" ||
        severity === "all" ||
        x.severity_label === severity) &&
      (mode !== "events" || type === "all" || x.event_type === type),
  );
  const pages = Math.max(1, Math.ceil(list.length / size)),
    p = Math.min(page, pages),
    rows = list.slice((p - 1) * size, p * size);
  const clear = () => {
    setQ("");
    setSeverity("all");
    setType("all");
    setPage(1);
  };
  return (
    <section className="panel">
      <div className="toolbar">
        <input
          aria-label={mode === "alerts" ? "Search alerts" : "Search events"}
          placeholder="Search signatures, IPs, protocol..."
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
        />
        {mode === "alerts" ? (
          <label>
            Severity{" "}
            <select
              aria-label="Filter by severity"
              value={severity}
              onChange={(e) => {
                setSeverity(e.target.value);
                setPage(1);
              }}
            >
              <option value="all">All severities</option>
              {["critical", "high", "medium", "low"].map((x) => (
                <option key={x} value={x}>
                  {x}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <label>
            Event type{" "}
            <select
              aria-label="Filter by event type"
              value={type}
              onChange={(e) => {
                setType(e.target.value);
                setPage(1);
              }}
            >
              <option value="all">All types</option>
              {types.map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        )}
        <span aria-live="polite">{list.length} records</span>
      </div>
      {!records.length ? (
        <div className="empty">
          <h2>No {mode === "alerts" ? "alerts" : "events"} available</h2>
          <p>No stored records for this tenant.</p>
        </div>
      ) : !rows.length ? (
        <div className="empty">
          <h2>No matching records</h2>
          <p>Try another search or filter.</p>
          <button onClick={clear} type="button">
            Clear filters
          </button>
        </div>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {mode === "alerts" && <th>SEVERITY</th>}
                <th>DETECTION / EVENT</th>
                <th>SOURCE</th>
                <th>DESTINATION</th>
                <th>PROTOCOL</th>
                <th>TIME (UTC)</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((x) => (
                <tr key={x.id}>
                  {mode === "alerts" && (
                    <td>
                      <span className={`sev ${x.severity_label ?? "unknown"}`}>
                        {x.severity_label ?? "Unrated"}
                      </span>
                    </td>
                  )}
                  <td>
                    <b>{x.signature ?? x.event_type}</b>
                    <small>
                      {x.event_type}
                      {x.severity !== null ? ` · severity ${x.severity}` : ""}
                    </small>
                  </td>
                  <td className="mono">
                    {x.src_ip ?? "—"}
                    {x.src_port ? ":" + x.src_port : ""}
                  </td>
                  <td className="mono">
                    {x.dest_ip ?? "—"}
                    {x.dest_port ? ":" + x.dest_port : ""}
                  </td>
                  <td>{x.protocol ?? "—"}</td>
                  <td>
                    {x.timestamp
                      ? new Intl.DateTimeFormat("en-GB", {
                          dateStyle: "medium",
                          timeStyle: "short",
                          timeZone: "UTC",
                        }).format(new Date(x.timestamp)) + " UTC"
                      : "—"}
                  </td>
                  <td>
                    <Link
                      href={
                        mode === "alerts"
                          ? `/alerts/${x.id}`
                          : `/events/${x.id}`
                      }
                    >
                      Details →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {list.length > 0 && (
        <div className="pagination">
          <span>
            Showing {(p - 1) * size + 1}–{Math.min(p * size, list.length)} of{" "}
            {list.length}
          </span>
          <button
            aria-label="Previous page"
            disabled={p === 1}
            onClick={() => setPage(p - 1)}
          >
            ←
          </button>
          <span>
            {p}/{pages}
          </span>
          <button
            aria-label="Next page"
            disabled={p === pages}
            onClick={() => setPage(p + 1)}
          >
            →
          </button>
        </div>
      )}
      {records.length === 500 && (
        <p className="cap">
          Latest 500 records only; filters apply to this result set.
        </p>
      )}
    </section>
  );
}
