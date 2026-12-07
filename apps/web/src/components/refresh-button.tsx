"use client";
import { useRouter } from "next/navigation";
export function RefreshButton() {
  const r = useRouter();
  return (
    <button
      className="control-button"
      type="button"
      onClick={() => r.refresh()}
      aria-label="Refresh telemetry"
    >
      Refresh
    </button>
  );
}
