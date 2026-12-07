"use client";

import Link from "next/link";
import type { AuthRole } from "@/lib/auth";
import { useEffect, useState } from "react";

const navigation: Array<[string, string, AuthRole[]]> = [
  ["/", "Security Overview", ["administrator", "analyst", "viewer"]],
  ["/alerts", "Security Alerts", ["administrator", "analyst"]],
  ["/events", "Event Explorer", ["administrator", "analyst"]],
  ["/assets", "Network Assets", ["administrator", "analyst"]],
  ["/sensors", "Sensors", ["administrator", "analyst"]],
  ["/investigations", "Investigations", ["administrator", "analyst"]],
  ["/users", "User Administration", ["administrator"]],
] as const;

export function MobileNavigation({
  activePath,
  role,
}: {
  activePath: string;
  role: "administrator" | "analyst" | "viewer";
}) {
  const [open, setOpen] = useState(false);
  const visibleNavigation = navigation.filter(([, , roles]) => roles.includes(role));

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [open]);

  return (
    <>
      <button
        type="button"
        className="mobile-menu-button"
        aria-label={open ? "Close navigation menu" : "Open navigation menu"}
        aria-expanded={open}
        aria-controls="mobile-navigation-drawer"
        onClick={() => setOpen((value) => !value)}
      >
        <span aria-hidden="true">{open ? "×" : "☰"}</span>
      </button>
      {open && (
        <div className="mobile-nav-layer">
          <button
            type="button"
            className="mobile-nav-scrim"
            aria-label="Close navigation menu"
            onClick={() => setOpen(false)}
          />
          <aside
            id="mobile-navigation-drawer"
            className="mobile-drawer"
            aria-label="Navigation menu"
          >
            <div className="mobile-drawer-heading">
              <span>WORKSPACE</span>
              <button
                type="button"
                className="drawer-close"
                aria-label="Close navigation menu"
                onClick={() => setOpen(false)}
              >
                ×
              </button>
            </div>
            <nav>
              {visibleNavigation.map(([href, label]) => {
                const active =
                  activePath === href || activePath.startsWith(href + "/");
                return (
                  <Link
                    key={href}
                    href={href}
                    aria-current={active ? "page" : undefined}
                    className={active ? "drawer-link active" : "drawer-link"}
                    onClick={() => setOpen(false)}
                  >
                    {label}
                  </Link>
                );
              })}
            </nav>
            <p className="drawer-note">
              Move between telemetry, alerts, and visibility sections.
            </p>
          </aside>
        </div>
      )}
    </>
  );
}
