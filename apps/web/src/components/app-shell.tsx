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

type NavItem = { href: string; label: string; icon: string; roles: AuthRole[] };
const navGroups: Array<{ label: string; items: NavItem[] }> = [
  { label: "MONITOR", items: [
    { href: "/", label: "Security Overview", icon: "⌂", roles: ["administrator", "analyst", "viewer"] },
    { href: "/alerts", label: "Security Alerts", icon: "!", roles: ["administrator", "analyst"] },
    { href: "/events", label: "Event Explorer", icon: "≋", roles: ["administrator", "analyst"] },
  ] },
  { label: "VISIBILITY", items: [
    { href: "/assets", label: "Network Assets", icon: "◈", roles: ["administrator", "analyst"] },
    { href: "/sensors", label: "Sensors", icon: "⌁", roles: ["administrator", "analyst"] },
    { href: "/investigations", label: "Investigations", icon: "◎", roles: ["administrator", "analyst"] },
  ] },
  { label: "ADMINISTRATION", items: [
    { href: "/users", label: "User Administration", icon: "♙", roles: ["administrator"] },
  ] },
];

function isActive(activePath: string, href: string) { return activePath === href || activePath.startsWith(`${href}/`); }

export function AppShell({ activePath, title, description, dashboard, children }: { activePath: string; title: string; description: string; dashboard?: DashboardData | null; children: ReactNode }) {
  const user = useAuth();
  const sourceTone = dashboard?.source_state === "connected" ? "success" : dashboard?.source_state === "waiting" ? "warning" : "neutral";
  const sourceLabel = dashboard?.source_state === "connected" ? "EVE source connected" : dashboard?.source_state === "waiting" ? "Waiting for EVE source" : "Source state unavailable";
  return <main className="app-frame">
    <aside className="sidebar"><Link href="/" className="brand" aria-label="Network Sentinel security overview"><b>N</b><span><strong>NETWORK <i>SENTINEL</i></strong><small>SECURITY OPERATIONS</small></span></Link><div className="workspace-context"><span className="workspace-label">WORKSPACE</span><span className="workspace-name">Local tenant</span></div><nav className="sidebar-nav" aria-label="Main navigation">{navGroups.map((group) => { const items = group.items.filter((item) => item.roles.includes(user.role)); if (!items.length) return null; return <div className="nav-group" key={group.label}><p className="nav-caption">{group.label}</p>{items.map((item) => <Link key={item.href} href={item.href} aria-current={isActive(activePath, item.href) ? "page" : undefined} className={`nav-link ${isActive(activePath, item.href) ? "active" : ""}`}><span className="nav-icon" aria-hidden="true">{item.icon}</span><span>{item.label}</span></Link>)}</div>; })}</nav><div className="sidebar-bottom"><StatusIndicator label={sourceLabel} tone={sourceTone} /><small>Tenant {dashboard?.tenant_id ?? "unavailable"}</small><small>{user.username} · {user.role}</small></div></aside>
    <section className="main-area"><header className="topbar"><MobileNavigation activePath={activePath} role={user.role} /><span className="mobile-brand">NETWORK <i>SENTINEL</i></span><span className="breadcrumb"><span>SECURITY OPERATIONS</span><b>/</b>{title}</span><span className={`api-state ${dashboard ? "green" : "red"}`}><StatusIndicator label={dashboard ? "API connected" : "API unavailable"} tone={dashboard ? "success" : "danger"} /></span><RefreshButton /><LogoutButton /></header><div className="content"><PageHeader eyebrow="NETWORK SENTINEL / LOCAL TENANT" title={title} description={description} />{!dashboard && <p className="error" role="alert">Telemetry API unavailable. Start the local demo with ./scripts/run-demo.sh.</p>}{children}<footer>NETWORK SENTINEL · AUTHENTICATED ACCESS · PostgreSQL event store</footer></div></section>
  </main>;
}
