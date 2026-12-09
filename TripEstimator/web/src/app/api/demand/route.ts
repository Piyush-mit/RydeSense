import { NextRequest, NextResponse } from "next/server";

const ML_SERVICE_URL = process.env.ML_SERVICE_URL || "http://127.0.0.1:8000";

export async function GET(request: NextRequest) {
  const departureDatetime = request.nextUrl.searchParams.get("departure_datetime");

  if (!departureDatetime) {
    return NextResponse.json(
      { error: "Missing departure_datetime query parameter" },
      { status: 400 }
    );
  }

  try {
    const res = await fetch(
      `${ML_SERVICE_URL}/predict/demand?departure_datetime=${encodeURIComponent(departureDatetime)}`,
      { cache: "no-store" }
    );

    if (!res.ok) {
      const text = await res.text();
      return NextResponse.json(
        { error: "ML service error", detail: text },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data);
  } catch (err) {
    console.error("Failed to fetch demand heatmap:", err);
    return NextResponse.json(
      { error: "Could not reach ML service" },
      { status: 502 }
    );
  }
}