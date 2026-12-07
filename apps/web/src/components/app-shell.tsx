import Link from "next/link";
import type { ReactNode } from "react";
import type { DashboardData } from "@/lib/dashboard";
import { RefreshButton } from "./refresh-button";
import { MobileNavigation } from "./mobile-navigation";
const nav = [
  ["/", "Security Overview"],
  ["/alerts", "Security Alerts"],
  ["/events", "Event Explorer"],
  ["/assets", "Network Assets"],
  ["/sensors", "Sensors"],
  ["/investigations", "Investigations"],
] as const;
export function AppShell({
  activePath,
  title,
  description,
  dashboard,
  children,
}: {
  activePath: string;
  title: string;
  description: string;
  dashboard?: DashboardData | null;
  children: ReactNode;
}) {
  return (
    <main className="app-frame">
      <aside className="sidebar">
        <Link href="/" className="brand">
          <b>N</b>
          <span>
            <strong>
              NETWORK <i>SENTINEL</i>
            </strong>
            <small>SECURITY OPERATIONS</small>
          </span>
        </Link>
        <p className="nav-caption">WORKSPACE</p>
        <nav aria-label="Main navigation">
          {nav.map(([href, label]) => (
            <Link
              key={href}
              href={href}
              aria-current={
                activePath === href || activePath.startsWith(href + "/")
                  ? "page"
                  : undefined
              }
              className={`nav-link ${activePath === href || activePath.startsWith(href + "/") ? "active" : ""}`}
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span
            className={`dot ${dashboard?.source_state === "connected" ? "green" : dashboard?.source_state === "waiting" ? "amber" : ""}`}
          />
          {dashboard?.source_state === "connected"
            ? "EVE file present"
            : dashboard?.source_state === "waiting"
              ? "Waiting for EVE file"
              : "Source state unavailable"}
          <small>Tenant {dashboard?.tenant_id ?? "unavailable"}</small>
        </div>
      </aside>
      <section className="main-area">
        <header className="topbar">
          <MobileNavigation activePath={activePath} />
          <span className="mobile-brand">
            NETWORK <i>SENTINEL</i>
          </span>
          <span className="breadcrumb">
            SECURITY OPERATIONS / {title.toUpperCase()}
          </span>
          <span className={`api-state ${dashboard ? "green" : "red"}`}>
            {dashboard ? "API CONNECTED" : "API UNAVAILABLE"}
          </span>
          <RefreshButton />
        </header>
        <div className="content">
          <p className="eyebrow">NETWORK SENTINEL / LOCAL TENANT</p>
          <h1>{title}</h1>
          <p className="description">{description}</p>
          {!dashboard && (
            <p className="error" role="alert">
              Telemetry API unavailable. Start the local demo with
              ./scripts/run-demo.sh.
            </p>
          )}
          {children}
          <footer>
            NETWORK SENTINEL · LOCAL DEVELOPMENT · PostgreSQL event store
          </footer>
        </div>
      </section>
    </main>
  );
}
