"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const navigation = [
  ["/", "Security Overview"],
  ["/alerts", "Security Alerts"],
  ["/events", "Event Explorer"],
  ["/assets", "Network Assets"],
  ["/sensors", "Sensors"],
  ["/investigations", "Investigations"],
] as const;

export function MobileNavigation({ activePath }: { activePath: string }) {
  const [open, setOpen] = useState(false);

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
              {navigation.map(([href, label]) => {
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
