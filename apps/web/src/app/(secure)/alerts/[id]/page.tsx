import { requireRoles } from "@/lib/auth";
import { connection } from "next/server";
import { notFound } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { RecordDetail } from "@/components/record-detail";
import { getDashboardData, getSecurityEventDetail } from "@/lib/dashboard";
export default async function AlertDetail({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  await requireRoles("administrator", "analyst");
  await connection();
  const [{ id }, dashboard] = await Promise.all([params, getDashboardData()]);
  const parsedId = Number(id);
  if (!Number.isInteger(parsedId) || parsedId < 1) notFound();
  const result = await getSecurityEventDetail(parsedId);
  if (result.state === "not_found") notFound();
  return (
    <AppShell
      activePath="/alerts"
      title="Alert Detail"
      description="Stored detection event details."
      dashboard={dashboard}
    >
      {result.state === "unavailable" ? (
        <p className="error" role="alert">
          Alert details could not be retrieved from the API. Use Refresh to try
          again.
        </p>
      ) : result.event.event_type !== "alert" ? (
        notFound()
      ) : (
        <RecordDetail event={result.event} kind="alert" />
      )}
    </AppShell>
  );
}
