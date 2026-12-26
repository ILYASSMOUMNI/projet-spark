import { loadAnalyticsData } from "@/lib/analytics";
import { DashboardClient } from "@/components/DashboardClient";

export const dynamic = "force-dynamic";

export default function HomePage() {
  const data = loadAnalyticsData();
  return <DashboardClient data={data} />;
}
