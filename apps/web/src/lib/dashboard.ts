import { cookies } from "next/headers";

export type SuricataAlertMetadata = {
  gid?: number | null;
  signature_id?: number | null;
  revision?: number | null;
  category?: string | null;
  action?: string | null;
};

export type SuricataMetadata = {
  flow_id?: number | string | null;
  direction?: string | null;
  packet_source?: string | null;
  community_id?: string | null;
  interface?: string | null;
  transaction_id?: number | string | null;
  app_protocol?: string | null;
  alert?: SuricataAlertMetadata;
};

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
  metadata: SuricataMetadata;
  is_demo: boolean;
};

export type SecurityEventDetail = SecurityRecord & {
  raw_event: Record<string, unknown>;
};

export type SecurityEventDetailResult =
  | { state: "available"; event: SecurityEventDetail }
  | { state: "not_found" }
  | { state: "unavailable" };

export type DashboardAlert = SecurityRecord;

export type DashboardData = {
  tenant_id: string;
  source_state: "connected" | "waiting";
  last_event_at: string | null;
  total_events: number;
  alert_count: number;
  demo_alert_count: number;
  critical_count: number;
  unique_assets: number;
  severity_counts: Record<"critical" | "high" | "medium" | "low", number>;
  event_activity: Array<{ hour: string; count: number }>;
  alerts: DashboardAlert[];
};

async function sessionHeaders(): Promise<HeadersInit> {
  const jar = await cookies();
  const cookie = jar.toString();
  return cookie ? { cookie } : {};
}

function apiBaseUrl() {
  return process.env.API_URL ?? "http://127.0.0.1:8000";
}

export async function getDashboardData(): Promise<DashboardData | null> {
  try {
    const response = await fetch(new URL("/api/dashboard", apiBaseUrl()), {
      headers: await sessionHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) return null;
    return (await response.json()) as DashboardData;
  } catch {
    return null;
  }
}

export async function getSecurityEvents(
  limit = 500,
): Promise<SecurityRecord[] | null> {
  try {
    const response = await fetch(
      new URL(`/api/events?limit=${limit}`, apiBaseUrl()),
      {
        headers: await sessionHeaders(),
        cache: "no-store",
        signal: AbortSignal.timeout(5000),
      },
    );
    if (!response.ok) return null;
    const payload = (await response.json()) as {
      items?: SecurityRecord[];
    };
    return Array.isArray(payload.items) ? payload.items : null;
  } catch {
    return null;
  }
}

export async function getSecurityEventDetail(
  id: number,
): Promise<SecurityEventDetailResult> {
  try {
    const response = await fetch(new URL(`/api/events/${id}`, apiBaseUrl()), {
      headers: await sessionHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    if (response.status === 404) return { state: "not_found" };
    if (!response.ok) return { state: "unavailable" };
    const event = (await response.json()) as SecurityEventDetail;
    return { state: "available", event };
  } catch {
    return { state: "unavailable" };
  }
}
