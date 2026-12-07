export type DashboardAlert = {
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
  const apiUrl = process.env.API_URL ?? "http://127.0.0.1:8000";
  try {
    const response = await fetch(new URL("/api/dashboard", apiUrl), {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as DashboardData;
  } catch {
    return null;
  }
}
