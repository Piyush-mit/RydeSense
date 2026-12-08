import { NextResponse } from "next/server";
import { z } from "zod";

const ML_API_URL = process.env.ML_API_URL ?? "http://127.0.0.1:8000";

const TripRequestSchema = z.object({
  pickup_lat: z.number().min(40.5).max(41.0),
  pickup_lon: z.number().min(-74.3).max(-73.65),
  dropoff_lat: z.number().min(40.5).max(41.0),
  dropoff_lon: z.number().min(-74.3).max(-73.65),
  departure_datetime: z.string().min(10),
  passenger_count: z.number().int().min(1).max(6).default(1),
  step_minutes: z.number().int().min(15).max(60).default(30),
});

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const parsed = TripRequestSchema.safeParse(body);

    if (!parsed.success) {
      return NextResponse.json(
        { error: "Invalid trip parameters", details: parsed.error.flatten() },
        { status: 400 }
      );
    }

    const res = await fetch(`${ML_API_URL}/predict/trip`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      cache: "no-store",
    });

    if (!res.ok) {
      const errText = await res.text();
      return NextResponse.json(
        { error: "ML service error", details: errText },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data);
  } catch (err) {
    return NextResponse.json(
      {
        error: "Could not reach FastAPI server. Make sure uvicorn is running on port 8000.",
        details: err instanceof Error ? err.message : String(err),
      },
      { status: 502 }
    );
  }
}