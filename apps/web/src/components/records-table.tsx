"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { SecurityRecord } from "@/lib/dashboard";

const PAGE_SIZE = 10;

function address(ip: string | null, port: number | null) {
  if (!ip) return "Not available";
  return port ? `${ip}:${port}` : ip;
}

function formatTime(value: string | null) {
  if (!value) return "Time unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Invalid timestamp";
  return (
    new Intl.DateTimeFormat("en-GB", {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "UTC",
    }).format(date) + " UTC"
  );
}

export function RecordsTable({
  records,
  mode,
}: {
  records: SecurityRecord[];
  mode: "alerts" | "events";
}) {
  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState("all");
  const [type, setType] = useState("all");
  const [page, setPage] = useState(1);

  const eventTypes = useMemo(
    () => [...new Set(records.map((record) => record.event_type))].sort(),
    [records],
  );
  const filteredRecords = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return records.filter((record) => {
      const searchable = [
        record.signature,
        record.src_ip,
        record.dest_ip,
        record.protocol,
        record.event_type,
        record.severity_label,
        record.metadata.alert?.signature_id?.toString(),
        record.metadata.alert?.category,
        record.metadata.flow_id?.toString(),
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      return (
        searchable.includes(normalizedQuery) &&
        (mode !== "alerts" ||
          severity === "all" ||
          record.severity_label === severity) &&
        (mode !== "events" || type === "all" || record.event_type === type)
      );
    });
  }, [mode, query, records, severity, type]);

  const pageCount = Math.max(1, Math.ceil(filteredRecords.length / PAGE_SIZE));
  const currentPage = Math.min(page, pageCount);
  const visibleRecords = filteredRecords.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE,
  );

  function clearFilters() {
    setQuery("");
    setSeverity("all");
    setType("all");
    setPage(1);
  }

  return (
    <section className="panel records-panel">
      <div className="records-toolbar">
        <label className="search-field">
          <span aria-hidden="true">⌕</span>
          <input
            aria-label={mode === "alerts" ? "Search alerts" : "Search events"}
            placeholder="Search signature, IP, protocol, or ID"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setPage(1);
            }}
          />
        </label>
        {mode === "alerts" ? (
          <label className="filter-label">
            Severity
            <select
              aria-label="Filter by severity"
              value={severity}
              onChange={(event) => {
                setSeverity(event.target.value);
                setPage(1);
              }}
            >
              <option value="all">All severities</option>
              {["critical", "high", "medium", "low"].map((value) => (
                <option key={value} value={value}>
                  {value[0].toUpperCase() + value.slice(1)}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <label className="filter-label">
            Event type
            <select
              aria-label="Filter by event type"
              value={type}
              onChange={(event) => {
                setType(event.target.value);
                setPage(1);
              }}
            >
              <option value="all">All types</option>
              {eventTypes.map((eventType) => (
                <option key={eventType} value={eventType}>
                  {eventType}
                </option>
              ))}
            </select>
          </label>
        )}
        <span className="result-count" aria-live="polite">
          {filteredRecords.length.toLocaleString()} records
        </span>
      </div>

      {records.length === 0 ? (
        <div className="empty">
          <span className="empty-icon" aria-hidden="true">
            ⌁
          </span>
          <h2>No {mode === "alerts" ? "alerts" : "events"} available</h2>
          <p>No records have been stored for this tenant yet.</p>
        </div>
      ) : filteredRecords.length === 0 ? (
        <div className="empty">
          <span className="empty-icon" aria-hidden="true">
            ⌕
          </span>
          <h2>No matching records</h2>
          <p>Try another search term or filter.</p>
          <button onClick={clearFilters} type="button">
            Clear filters
          </button>
        </div>
      ) : (
        <>
          <div className="scroll desktop-record-table">
            <table>
              <thead>
                <tr>
                  {mode === "alerts" && <th>SEVERITY</th>}
                  <th>{mode === "alerts" ? "DETECTION" : "EVENT"}</th>
                  <th>SOURCE</th>
                  <th>DESTINATION</th>
                  <th>PROTOCOL</th>
                  <th>TIME (UTC)</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {visibleRecords.map((record) => (
                  <tr key={record.id}>
                    {mode === "alerts" && (
                      <td>
                        <span
                          className={`sev ${record.severity_label ?? "unknown"}`}
                        >
                          {record.severity_label ?? "Unrated"}
                        </span>
                      </td>
                    )}
                    <td>
                      <div className="record-name">
                        <b>{record.signature ?? record.event_type}</b>
                        {record.is_demo && (
                          <span className="demo-badge">DEMO</span>
                        )}
                      </div>
                      <small>{record.event_type}</small>
                    </td>
                    <td className="mono">
                      {address(record.src_ip, record.src_port)}
                    </td>
                    <td className="mono">
                      {address(record.dest_ip, record.dest_port)}
                    </td>
                    <td>{record.protocol ?? "Not available"}</td>
                    <td>{formatTime(record.timestamp)}</td>
                    <td>
                      <Link
                        href={
                          mode === "alerts"
                            ? `/alerts/${record.id}`
                            : `/events/${record.id}`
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
          <div className="record-cards">
            {visibleRecords.map((record) => (
              <article className="record-card" key={record.id}>
                <div className="record-card-top">
                  {mode === "alerts" ? (
                    <span
                      className={`sev ${record.severity_label ?? "unknown"}`}
                    >
                      {record.severity_label ?? "Unrated"}
                    </span>
                  ) : (
                    <span className="event-type-badge">
                      {record.event_type}
                    </span>
                  )}
                  {record.is_demo && (
                    <span className="demo-badge">CONTROLLED DEMO</span>
                  )}
                </div>
                <h2>{record.signature ?? record.event_type}</h2>
                <div className="record-card-grid">
                  <div>
                    <span>Source</span>
                    <strong>{address(record.src_ip, record.src_port)}</strong>
                  </div>
                  <div>
                    <span>Destination</span>
                    <strong>{address(record.dest_ip, record.dest_port)}</strong>
                  </div>
                  <div>
                    <span>Protocol</span>
                    <strong>{record.protocol ?? "Not available"}</strong>
                  </div>
                  <div>
                    <span>Time (UTC)</span>
                    <strong>{formatTime(record.timestamp)}</strong>
                  </div>
                </div>
                <Link
                  href={
                    mode === "alerts"
                      ? `/alerts/${record.id}`
                      : `/events/${record.id}`
                  }
                  className="record-card-link"
                >
                  Open details <span aria-hidden="true">→</span>
                </Link>
              </article>
            ))}
          </div>
        </>
      )}

      {filteredRecords.length > 0 && (
        <div className="pagination">
          <span>
            Showing {(currentPage - 1) * PAGE_SIZE + 1}–
            {Math.min(currentPage * PAGE_SIZE, filteredRecords.length)} of{" "}
            {filteredRecords.length}
          </span>
          <div>
            <button
              aria-label="Previous page"
              disabled={currentPage === 1}
              onClick={() => setPage(currentPage - 1)}
              type="button"
            >
              ←
            </button>
            <span>
              {currentPage} / {pageCount}
            </span>
            <button
              aria-label="Next page"
              disabled={currentPage === pageCount}
              onClick={() => setPage(currentPage + 1)}
              type="button"
            >
              →
            </button>
          </div>
        </div>
      )}
      {records.length >= 500 && (
        <p className="cap">
          Showing the latest 500 records returned by the API. Filters apply to
          this result set.
        </p>
      )}
    </section>
  );
}
