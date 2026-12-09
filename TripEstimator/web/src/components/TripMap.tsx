"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { DemandCell } from "@/types/trip";
import { Switch } from "@/components/ui/switch";

interface TripMapProps {
  pickup: [number, number];
  dropoff: [number, number];
  activePin: "pickup" | "dropoff";
  isDark: boolean;
  onSelectPoint: (lat: number, lon: number) => void;
  demandCells?: DemandCell[];
  showDemandHeatmap?: boolean;
  onToggleDemandHeatmap?: (checked: boolean) => void;
  demandLoading?: boolean;
}

function getDemandColor(intensity: number): string {
  if (intensity >= 0.75) return "#ef4444"; // Red (Peak hotspot)
  if (intensity >= 0.5) return "#f97316";  // Orange (High)
  if (intensity >= 0.25) return "#f59e0b"; // Amber (Moderate)
  if (intensity >= 0.08) return "#eab308"; // Yellow (Low-Moderate)
  return "#3b82f6";                        // Blue (Quiet)
}

const makePinIcon = (bg: string, ring: string, label: string) =>
  L.divIcon({
    className: "",
    html: `<div style="
      background:${bg};
      color:#ffffff;
      width:30px;
      height:30px;
      border-radius:9999px;
      display:flex;
      align-items:center;
      justify-content:center;
      font-weight:700;
      font-size:12px;
      border:2.5px solid #ffffff;
      box-shadow:0 0 0 4px ${ring}, 0 4px 10px rgba(0,0,0,0.4);
    ">${label}</div>`,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
  });

export default function TripMap({
  pickup,
  dropoff,
  activePin,
  isDark,
  onSelectPoint,
  demandCells = [],
  showDemandHeatmap = false,
  onToggleDemandHeatmap,
  demandLoading = false,
}: TripMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const pickupMarkerRef = useRef<L.Marker | null>(null);
  const dropoffMarkerRef = useRef<L.Marker | null>(null);
  const lineRef = useRef<L.Polyline | null>(null);
  const demandLayerRef = useRef<L.LayerGroup | null>(null);
  const onSelectRef = useRef(onSelectPoint);

  onSelectRef.current = onSelectPoint;

  // 1. Initialize Leaflet map
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [40.745, -73.985],
      zoom: 12,
      minZoom: 10,
      zoomControl: true,
      maxBounds: [
        [40.5, -74.3],
        [41.0, -73.65],
      ],
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    map.on("click", (e: L.LeafletMouseEvent) => {
      onSelectRef.current(
        Number(e.latlng.lat.toFixed(5)),
        Number(e.latlng.lng.toFixed(5))
      );
    });

    demandLayerRef.current = L.layerGroup().addTo(map);

    pickupMarkerRef.current = L.marker(pickup, {
      icon: makePinIcon("#10b981", "rgba(16,185,129,0.25)", "P"),
    }).addTo(map);

    dropoffMarkerRef.current = L.marker(dropoff, {
      icon: makePinIcon("#f43f5e", "rgba(244,63,94,0.25)", "D"),
    }).addTo(map);

    lineRef.current = L.polyline([pickup, dropoff], {
      color: isDark ? "#38bdf8" : "#0f172a",
      weight: 3,
      opacity: 0.85,
      dashArray: "7, 7",
    }).addTo(map);

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      demandLayerRef.current = null;
    };
  }, []);

  // 2. Render / clear H3 demand hexagons
  useEffect(() => {
    const layer = demandLayerRef.current;
    if (!layer) return;

    layer.clearLayers();

    if (!showDemandHeatmap || demandCells.length === 0) {
      return;
    }

    for (const cell of demandCells) {
      if (cell.predicted_pickups <= 0) continue;

      const color = getDemandColor(cell.intensity);
      const fillOpacity = Math.min(0.18 + cell.intensity * 0.57, 0.75);

      const polygon = L.polygon(cell.boundary, {
        color,
        weight: 0.6,
        opacity: 0.35,
        fillColor: color,
        fillOpacity,
        interactive: true,
      });

      polygon.bindTooltip(
        `<div style="font-size:12px;line-height:1.35">
          <strong>${Math.round(cell.predicted_pickups)}</strong> pickups/hr<br/>
          <span style="opacity:0.75">Intensity: ${Math.round(cell.intensity * 100)}%</span>
        </div>`,
        { sticky: true, direction: "top" }
      );

      polygon.addTo(layer);
    }
  }, [demandCells, showDemandHeatmap]);

  // 3. Update pickup/dropoff markers and connecting line
  useEffect(() => {
    pickupMarkerRef.current?.setLatLng(pickup);
    dropoffMarkerRef.current?.setLatLng(dropoff);
    lineRef.current?.setLatLngs([pickup, dropoff]);
  }, [pickup, dropoff]);

  // 4. Update route line color on theme change
  useEffect(() => {
    lineRef.current?.setStyle({
      color: isDark ? "#38bdf8" : "#0f172a",
    });
  }, [isDark]);

  return (
    <div
      className={`relative h-115 w-full overflow-hidden rounded-xl border ${
        isDark
          ? "dark-map border-slate-800 bg-slate-900"
          : "light-map border-slate-200/80 bg-slate-100"
      }`}
    >
      <div ref={containerRef} className="h-full w-full" />

      {/* Top-right pin placement indicator */}
      <div
        className={`pointer-events-none absolute top-3 right-3 z-400 flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur ${
          isDark
            ? "border-slate-700 bg-slate-900/90 text-slate-300"
            : "border-slate-200/80 bg-white/95 text-slate-700"
        }`}
      >
        <span
          className={`h-2 w-2 rounded-full ${
            activePin === "pickup" ? "bg-emerald-500" : "bg-rose-500"
          }`}
        />
        Click map to place{" "}
        <span className={`font-semibold ${isDark ? "text-white" : "text-slate-900"}`}>
          {activePin === "pickup" ? "Pickup" : "Dropoff"}
        </span>
      </div>

      {/* Bottom-left Demand Heatmap toggle & legend */}
      {onToggleDemandHeatmap && (
        <div
          className={`absolute bottom-3 left-3 z-400 flex flex-col gap-2 rounded-lg border px-3 py-2 shadow-md backdrop-blur-sm ${
            isDark
              ? "border-slate-700 bg-slate-900/90 text-slate-200"
              : "border-slate-200/80 bg-white/95 text-slate-800"
          }`}
        >
          <label className="flex cursor-pointer items-center gap-2 text-xs font-medium">
            <Switch
              checked={showDemandHeatmap}
              onCheckedChange={onToggleDemandHeatmap}
            />
            <span>{demandLoading ? "Loading Demand..." : "Demand Heatmap"}</span>
          </label>

          {showDemandHeatmap && (
            <div className="flex items-center gap-1.5 text-[10px] text-muted-foreground">
              <span>Low</span>
              <div className="h-2 w-24 rounded-full bg-linear-to-r from-blue-500 via-amber-500 to-red-500" />
              <span>Peak</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}