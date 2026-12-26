import { NextResponse } from "next/server";
import { loadAnalyticsData } from "@/lib/analytics";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const data = loadAnalyticsData();
    return NextResponse.json(data);
  } catch (err) {
    const message = err instanceof Error ? err.message : "Failed to load analytics evidence";
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
