import { connection } from "next/server";
import { notFound } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { RecordDetail } from "@/components/record-detail";
import { getDashboardData, getSecurityEvents } from "@/lib/dashboard";
export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  await connection();
  const [{ id }, d, e] = await Promise.all([
    params,
    getDashboardData(),
    getSecurityEvents(),
  ]);
  const r = e?.find((x) => x.id === Number(id));
  if (!r) notFound();
  return (
    <AppShell
      activePath="/events"
      title="Event Detail"
      description="Stored Suricata event details."
      dashboard={d}
    >
      <RecordDetail record={r} kind="event" />
    </AppShell>
  );
}
