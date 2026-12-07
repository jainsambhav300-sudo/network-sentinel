export type SecurityRecord = {
  id: number;
  timestamp: string | null;
  event_type: string;
  src_ip: string | null;
  src_port: number | null;
  dest_ip: string | null;
  dest_port: number | null;
  protocol: string | null;
  severity: number | null;
  severity_label: string | null;
  signature: string | null;
};
export type DashboardAlert = SecurityRecord;
export type DashboardData = {
  tenant_id: string;
  source_state: "connected" | "waiting";
  last_event_at: string | null;
  total_events: number;
  alert_count: number;
  critical_count: number;
  unique_assets: number;
  severity_counts: Record<"critical" | "high" | "medium" | "low", number>;
  event_activity: Array<{ hour: string; count: number }>;
  alerts: DashboardAlert[];
};
export async function getDashboardData(): Promise<DashboardData | null> {
  const u = process.env.API_URL ?? "http://127.0.0.1:8000";
  try {
    const r = await fetch(new URL("/api/dashboard", u), {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (!r.ok) return null;
    return (await r.json()) as DashboardData;
  } catch {
    return null;
  }
}
export async function getSecurityEvents(
  limit = 500,
): Promise<SecurityRecord[] | null> {
  const u = process.env.API_URL ?? "http://127.0.0.1:8000";
  try {
    const r = await fetch(new URL(`/api/events?limit=${limit}`, u), {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    if (!r.ok) return null;
    const d = (await r.json()) as { items?: SecurityRecord[] };
    return Array.isArray(d.items) ? d.items : null;
  } catch {
    return null;
  }
}
