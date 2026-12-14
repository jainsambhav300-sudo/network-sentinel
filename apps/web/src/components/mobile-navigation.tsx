"use client";

import Link from "next/link";
import type { AuthRole } from "@/lib/auth";
import { useEffect, useState } from "react";

type Item = { href: string; label: string; icon: string; roles: AuthRole[] };
const navigation: Item[] = [
  { href: "/", label: "Security Overview", icon: "⌂", roles: ["administrator", "analyst", "viewer"] },
  { href: "/alerts", label: "Security Alerts", icon: "!", roles: ["administrator", "analyst"] },
  { href: "/events", label: "Event Explorer", icon: "≋", roles: ["administrator", "analyst"] },
  { href: "/assets", label: "Network Assets", icon: "◈", roles: ["administrator", "analyst"] },
  { href: "/sensors", label: "Sensors", icon: "⌁", roles: ["administrator", "analyst"] },
  { href: "/investigations", label: "Investigations", icon: "◎", roles: ["administrator", "analyst"] },
  { href: "/users", label: "User Administration", icon: "♙", roles: ["administrator"] },
];

export function MobileNavigation({ activePath, role }: { activePath: string; role: AuthRole }) {
  const [open, setOpen] = useState(false);
  const visibleNavigation = navigation.filter((item) => item.roles.includes(role));
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", handleKeyDown); document.body.style.overflow = ""; };
  }, [open]);
  return <>
    <button type="button" className="mobile-menu-button" aria-label={open ? "Close navigation menu" : "Open navigation menu"} aria-expanded={open} aria-controls="mobile-navigation-drawer" onClick={() => setOpen((value) => !value)}><span aria-hidden="true">{open ? "×" : "☰"}</span></button>
    {open && <div className="mobile-nav-layer"><button type="button" className="mobile-nav-scrim" aria-label="Close navigation menu" onClick={() => setOpen(false)} /><aside id="mobile-navigation-drawer" className="mobile-drawer" aria-label="Navigation menu"><div className="mobile-drawer-brand"><span className="drawer-mark">N</span><span><strong>NETWORK <i>SENTINEL</i></strong><small>{role.toUpperCase()} ACCESS</small></span><button type="button" className="drawer-close" aria-label="Close navigation menu" onClick={() => setOpen(false)}>×</button></div><nav>{visibleNavigation.map((item) => { const active = activePath === item.href || activePath.startsWith(`${item.href}/`); return <Link key={item.href} href={item.href} aria-current={active ? "page" : undefined} className={`drawer-link ${active ? "active" : ""}`} onClick={() => setOpen(false)}><span className="nav-icon" aria-hidden="true">{item.icon}</span>{item.label}</Link>; })}</nav><p className="drawer-note">Telemetry, alerts and network visibility for the current tenant.</p></aside></div>}
  </>;
}
