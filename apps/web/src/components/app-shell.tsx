"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import type { DashboardData } from "@/lib/dashboard";
import type { AuthRole } from "@/lib/auth";
import { useAuth } from "@/components/auth-provider";
import { LogoutButton } from "@/components/logout-button";
import { RefreshButton } from "./refresh-button";
import { MobileNavigation } from "./mobile-navigation";
import { PageHeader, StatusIndicator } from "./ui";

const nav: Array<[string, string, AuthRole[]]> = [
  ["/", "Security Overview", ["administrator", "analyst", "viewer"]],
  ["/alerts", "Security Alerts", ["administrator", "analyst"]],
  ["/events", "Event Explorer", ["administrator", "analyst"]],
  ["/assets", "Network Assets", ["administrator", "analyst"]],
  ["/sensors", "Sensors", ["administrator", "analyst"]],
  ["/investigations", "Investigations", ["administrator", "analyst"]],
  ["/users", "User Administration", ["administrator"]],
];

export function AppShell({ activePath, title, description, dashboard, children }: { activePath: string; title: string; description: string; dashboard?: DashboardData | null; children: ReactNode }) {
  const user = useAuth();
  const visibleNavigation = nav.filter(([, , roles]) => roles.includes(user.role));
  const sourceTone = dashboard?.source_state === "connected" ? "success" : dashboard?.source_state === "waiting" ? "warning" : "neutral";
  const sourceLabel = dashboard?.source_state === "connected" ? "EVE source connected" : dashboard?.source_state === "waiting" ? "Waiting for EVE source" : "Source state unavailable";
  return <main className="app-frame">
    <aside className="sidebar"><Link href="/" className="brand"><b>N</b><span><strong>NETWORK <i>SENTINEL</i></strong><small>SECURITY OPERATIONS</small></span></Link><p className="nav-caption">WORKSPACE</p><nav aria-label="Main navigation">{visibleNavigation.map(([href, label]) => <Link key={href} href={href} aria-current={activePath === href || activePath.startsWith(href + "/") ? "page" : undefined} className={`nav-link ${activePath === href || activePath.startsWith(href + "/") ? "active" : ""}`}>{label}</Link>)}</nav><div className="sidebar-bottom"><StatusIndicator label={sourceLabel} tone={sourceTone} /><small>Tenant {dashboard?.tenant_id ?? "unavailable"}</small><small>{user.username} · {user.role}</small></div></aside>
    <section className="main-area"><header className="topbar"><MobileNavigation activePath={activePath} role={user.role} /><span className="mobile-brand">NETWORK <i>SENTINEL</i></span><span className="breadcrumb">SECURITY OPERATIONS / {title.toUpperCase()}</span><span className={`api-state ${dashboard ? "green" : "red"}`}><StatusIndicator label={dashboard ? "API connected" : "API unavailable"} tone={dashboard ? "success" : "danger"} /></span><RefreshButton /><LogoutButton /></header><div className="content"><PageHeader eyebrow="NETWORK SENTINEL / LOCAL TENANT" title={title} description={description} />{!dashboard && <p className="error" role="alert">Telemetry API unavailable. Start the local demo with ./scripts/run-demo.sh.</p>}{children}<footer>NETWORK SENTINEL · AUTHENTICATED ACCESS · PostgreSQL event store</footer></div></section>
  </main>;
}
