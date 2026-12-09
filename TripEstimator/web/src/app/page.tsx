"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  Clock,
  DollarSign,
  Loader2,
  MapPin,
  Moon,
  Navigation,
  Sparkles,
  Sun,
  TrendingDown,
  Zap,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import FareDurationChart from "@/components/FareDurationChart";
import type {
  DemandCell,
  DemandResponse,
  TripEstimateResponse,
} from "@/types/trip";

const TripMap = dynamic(() => import("@/components/TripMap"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[460px] items-center justify-center rounded-xl border bg-muted/40 text-sm text-muted-foreground">
      Loading NYC map...
    </div>
  ),
});

const PRESETS = [
  {
    name: "Times Sq → Wall St",
    pickup: [40.758, -73.9855] as [number, number],
    dropoff: [40.7074, -74.0113] as [number, number],
  },
  {
    name: "Midtown → JFK",
    pickup: [40.7549, -73.984] as [number, number],
    dropoff: [40.6413, -73.7781] as [number, number],
  },
  {
    name: "Central Park → Brooklyn Br",
    pickup: [40.7711, -73.9742] as [number, number],
    dropoff: [40.7061, -73.9969] as [number, number],
  },
  {
    name: "Penn Station → LGA",
    pickup: [40.7506, -73.9935] as [number, number],
    dropoff: [40.7769, -73.874] as [number, number],
  },
  {
    name: "SoHo → Upper East Side",
    pickup: [40.7233, -74.003] as [number, number],
    dropoff: [40.7736, -73.9566] as [number, number],
  },
  {
    name: "Grand Central → EWR",
    pickup: [40.7527, -73.9772] as [number, number],
    dropoff: [40.6895, -74.1745] as [number, number],
  },
  {
    name: "Williamsburg → Midtown",
    pickup: [40.7081, -73.9571] as [number, number],
    dropoff: [40.7549, -73.984] as [number, number],
  },
];

export default function HomePage() {
  const [isDark, setIsDark] = useState(true);
  const [pickup, setPickup] = useState<[number, number]>(PRESETS[0].pickup);
  const [dropoff, setDropoff] = useState<[number, number]>(PRESETS[0].dropoff);
  const [activePin, setActivePin] = useState<"pickup" | "dropoff">("pickup");
  const [departure, setDeparture] = useState("2016-03-16T09:00");
  const [passengers, setPassengers] = useState(1);

  const [result, setResult] = useState<TripEstimateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Demand Heatmap state
  const [showDemandHeatmap, setShowDemandHeatmap] = useState(false);
  const [demandCells, setDemandCells] = useState<DemandCell[]>([]);
  const [demandLoading, setDemandLoading] = useState(false);

  // Sync shadcn/ui dark class on <html>
  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
  }, [isDark]);

  // Fetch H3 demand heatmap when toggled on or departure time changes
  useEffect(() => {
    if (!showDemandHeatmap) return;

    const controller = new AbortController();
    setDemandLoading(true);

    fetch(
      `/api/demand?departure_datetime=${encodeURIComponent(`${departure}:00`)}`,
      { signal: controller.signal }
    )
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load demand");
        return res.json();
      })
      .then((data: DemandResponse) => {
        setDemandCells(data.cells ?? []);
      })
      .catch((err) => {
        if (err.name !== "AbortError") console.error(err);
      })
      .finally(() => setDemandLoading(false));

    return () => controller.abort();
  }, [showDemandHeatmap, departure]);

  const handleMapClick = (lat: number, lon: number) => {
    if (activePin === "pickup") {
      setPickup([lat, lon]);
      setActivePin("dropoff");
    } else {
      setDropoff([lat, lon]);
      setActivePin("pickup");
    }
  };

  const handleSwap = () => {
    setPickup(dropoff);
    setDropoff(pickup);
  };

  const handleEstimate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/estimate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pickup_lat: pickup[0],
          pickup_lon: pickup[1],
          dropoff_lat: dropoff[0],
          dropoff_lon: dropoff[1],
          departure_datetime: `${departure}:00`,
          passenger_count: passengers,
          step_minutes: 30,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Prediction failed");
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  const requestedSlotLabel = useMemo(() => {
    const [, timePart = "09:00"] = departure.split("T");
    const [hh, mm] = timePart.split(":").map(Number);
    const snappedMin = mm < 15 ? "00" : mm < 45 ? "30" : "00";
    const snappedHr = mm >= 45 ? (hh + 1) % 24 : hh;
    return `${String(snappedHr).padStart(2, "0")}:${snappedMin}`;
  }, [departure]);

  const nearbySlots = useMemo(() => {
    if (!result) return [];
    const idx = result.schedule.findIndex((s) => s.time === requestedSlotLabel);
    if (idx === -1) return [];
    const start = Math.max(0, idx - 2);
    const end = Math.min(result.schedule.length, idx + 3);
    return result.schedule.slice(start, end);
  }, [result, requestedSlotLabel]);

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground transition-colors">
      {/* Top Navbar */}
      <nav className="sticky top-0 z-50 border-b bg-background/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
              <Navigation className="h-4 w-4 fill-current" />
            </div>
            <span className="text-base font-bold tracking-tight">RydeSense</span>
          </div>

          {/* shadcn/ui Dark Mode Switch */}
          <div className="flex items-center gap-2">
            <Sun className="h-3.5 w-3.5 text-muted-foreground" />
            <Switch
              checked={isDark}
              onCheckedChange={setIsDark}
              aria-label="Toggle dark mode"
            />
            <Moon className="h-3.5 w-3.5 text-muted-foreground" />
          </div>
        </div>
      </nav>

      <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-8">
        {/* Main Workspace */}
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left Panel: Route & Time Controls */}
          <Card className="flex flex-col justify-between lg:col-span-5">
            <CardHeader className="pb-4">
              <CardTitle className="text-xl">Plan Your Trip</CardTitle>
              <CardDescription className="text-xs">
                Select pickup & dropoff on the map or pick a popular NYC route.
              </CardDescription>
            </CardHeader>

            <CardContent className="flex flex-1 flex-col justify-between space-y-5">
              <div className="space-y-5">
                {/* Presets */}
                <div className="flex flex-wrap gap-1.5">
                  {PRESETS.map((p) => (
                    <Button
                      key={p.name}
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setPickup(p.pickup);
                        setDropoff(p.dropoff);
                      }}
                      className="h-7 rounded-full px-3 text-xs"
                    >
                      {p.name}
                    </Button>
                  ))}
                </div>

                {/* Pin Selector + Coordinates */}
                <div className="relative space-y-2.5">
                  <button
                    type="button"
                    onClick={() => setActivePin("pickup")}
                    className={`flex w-full items-center justify-between rounded-xl border p-3 text-left transition ${
                      activePin === "pickup"
                        ? "border-emerald-500/80 bg-emerald-500/10 ring-2 ring-emerald-500/20"
                        : "border-border bg-muted/30 hover:bg-muted/60"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="flex h-7 w-7 items-center justify-center rounded-full bg-emerald-500 text-xs font-bold text-white">
                        P
                      </span>
                      <div>
                        <div className="text-xs font-semibold">Pickup Location</div>
                        <div className="font-mono text-[11px] text-muted-foreground">
                          {pickup[0].toFixed(4)}, {pickup[1].toFixed(4)}
                        </div>
                      </div>
                    </div>
                    <MapPin
                      className={`h-4 w-4 ${
                        activePin === "pickup"
                          ? "text-emerald-500"
                          : "text-muted-foreground/40"
                      }`}
                    />
                  </button>

                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    onClick={handleSwap}
                    title="Swap pickup and dropoff"
                    className="absolute top-1/2 right-10 z-10 h-7 w-7 -translate-y-1/2 rounded-full bg-background shadow-sm"
                  >
                    <ArrowLeftRight className="h-3.5 w-3.5 rotate-90" />
                  </Button>

                  <button
                    type="button"
                    onClick={() => setActivePin("dropoff")}
                    className={`flex w-full items-center justify-between rounded-xl border p-3 text-left transition ${
                      activePin === "dropoff"
                        ? "border-rose-500/80 bg-rose-500/10 ring-2 ring-rose-500/20"
                        : "border-border bg-muted/30 hover:bg-muted/60"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="flex h-7 w-7 items-center justify-center rounded-full bg-rose-500 text-xs font-bold text-white">
                        D
                      </span>
                      <div>
                        <div className="text-xs font-semibold">Dropoff Location</div>
                        <div className="font-mono text-[11px] text-muted-foreground">
                          {dropoff[0].toFixed(4)}, {dropoff[1].toFixed(4)}
                        </div>
                      </div>
                    </div>
                    <MapPin
                      className={`h-4 w-4 ${
                        activePin === "dropoff"
                          ? "text-rose-500"
                          : "text-muted-foreground/40"
                      }`}
                    />
                  </button>
                </div>

                {/* Date/Time & Passengers */}
                <div className="grid grid-cols-3 gap-3">
                  <div className="col-span-2 space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Departure Time
                    </label>
                    <Input
                      type="datetime-local"
                      value={departure}
                      onChange={(e) => setDeparture(e.target.value)}
                      style={{ colorScheme: isDark ? "dark" : "light" }}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Riders
                    </label>
                    <Input
                      type="number"
                      min={1}
                      max={6}
                      value={passengers}
                      onChange={(e) => setPassengers(Number(e.target.value))}
                    />
                  </div>
                </div>
              </div>

              <div className="space-y-3 pt-2">
                <Button
                  type="button"
                  onClick={handleEstimate}
                  disabled={loading}
                  size="lg"
                  className="w-full gap-2 font-semibold"
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Estimating...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4 text-amber-500" />
                      Estimate Fare & Duration
                    </>
                  )}
                </Button>

                {error && (
                  <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
                    {error}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Right Panel: Interactive Map */}
          <Card className="p-3 lg:col-span-7">
            <TripMap
              pickup={pickup}
              dropoff={dropoff}
              activePin={activePin}
              isDark={isDark}
              onSelectPoint={handleMapClick}
              demandCells={demandCells}
              showDemandHeatmap={showDemandHeatmap}
              onToggleDemandHeatmap={setShowDemandHeatmap}
              demandLoading={demandLoading}
            />
          </Card>
        </div>

        {/* Results Dashboard */}
        {result && (
          <section className="space-y-6">
            {/* KPI Cards */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-xs font-medium text-muted-foreground">
                    Estimated Fare
                  </CardTitle>
                  <DollarSign className="h-4 w-4 text-sky-400" />
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold tracking-tight">
                    ${result.requested.fare_usd.toFixed(2)}
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Metered fare (excl. tolls & tip)
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-xs font-medium text-muted-foreground">
                    Estimated Duration
                  </CardTitle>
                  <Clock className="h-4 w-4 text-amber-400" />
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold tracking-tight">
                    {result.requested.duration_min.toFixed(1)}{" "}
                    <span className="text-lg font-medium text-muted-foreground">min</span>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    L1/L2 XGBoost ensemble
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-xs font-medium text-muted-foreground">
                    Cheapest Time Today
                  </CardTitle>
                  <TrendingDown className="h-4 w-4 text-emerald-500" />
                </CardHeader>
                <CardContent>
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-bold tracking-tight">
                      {result.best_time.cheapest.time}
                    </span>
                    <span className="text-sm font-semibold text-muted-foreground">
                      ${result.best_time.cheapest.fare_usd.toFixed(2)}
                    </span>
                  </div>
                  <Badge
                    variant="secondary"
                    className="mt-2 bg-emerald-500/15 text-emerald-500 hover:bg-emerald-500/20"
                  >
                    Save ${Math.abs(result.best_time.cheapest.fare_diff_usd).toFixed(2)}
                  </Badge>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-xs font-medium text-muted-foreground">
                    Fastest Time Today
                  </CardTitle>
                  <Zap className="h-4 w-4 text-amber-400" />
                </CardHeader>
                <CardContent>
                  <div className="flex items-baseline gap-2">
                    <span className="text-2xl font-bold tracking-tight">
                      {result.best_time.fastest.time}
                    </span>
                    <span className="text-sm font-semibold text-muted-foreground">
                      {result.best_time.fastest.duration_min.toFixed(1)} min
                    </span>
                  </div>
                  <Badge
                    variant="secondary"
                    className="mt-2 bg-amber-500/15 text-amber-500 hover:bg-amber-500/20"
                  >
                    {Math.abs(result.best_time.fastest.duration_diff_min).toFixed(1)} min faster
                  </Badge>
                </CardContent>
              </Card>
            </div>

            {/* Nearby Departure Windows (+/- 1h) */}
            {nearbySlots.length > 0 && (
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm">Nearby Departure Windows (±1 Hour)</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-2.5 sm:grid-cols-5">
                    {nearbySlots.map((slot) => {
                      const isSelected = slot.time === requestedSlotLabel;
                      return (
                        <div
                          key={slot.time}
                          className={`rounded-xl border p-3 transition ${
                            isSelected
                              ? "border-amber-400/70 bg-amber-400/10"
                              : "border-border bg-muted/30"
                          }`}
                        >
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-semibold">{slot.time}</span>
                            {isSelected && (
                              <Badge className="h-4 bg-amber-400 px-1.5 text-[10px] text-slate-950 hover:bg-amber-400">
                                Selected
                              </Badge>
                            )}
                          </div>
                          <div className="mt-1.5 text-lg font-bold">
                            ${slot.fare_usd.toFixed(2)}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {slot.duration_min.toFixed(1)} min
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* 24-Hour Comparison Chart */}
            <Card>
              <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 pb-4">
                <div>
                  <CardTitle className="text-base">24-Hour Fare & Duration Curve</CardTitle>
                  <CardDescription className="text-xs">
                    Hover any 30-minute slot to compare fare and travel time against your selected departure.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-4 text-xs font-medium text-muted-foreground">
                  <span className="flex items-center gap-1.5">
                    <span className={`h-2.5 w-2.5 rounded-full ${isDark ? "bg-sky-400" : "bg-slate-900"}`} />
                    Fare ($)
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                    Duration (min)
                  </span>
                </div>
              </CardHeader>
              <CardContent>
                <FareDurationChart
                  schedule={result.schedule}
                  requestedTimeLabel={requestedSlotLabel}
                  isDark={isDark}
                />
              </CardContent>
            </Card>
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t py-5">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 text-xs text-muted-foreground">
          <span>RydeSense</span>
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <span>Dual XGBoost · 33M+ Trips</span>
          </div>
        </div>
      </footer>
    </div>
  );
}