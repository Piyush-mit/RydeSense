"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

interface TripMapProps {
  pickup: [number, number];
  dropoff: [number, number];
  activePin: "pickup" | "dropoff";
  isDark: boolean;
  onSelectPoint: (lat: number, lon: number) => void;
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
}: TripMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const pickupMarkerRef = useRef<L.Marker | null>(null);
  const dropoffMarkerRef = useRef<L.Marker | null>(null);
  const lineRef = useRef<L.Polyline | null>(null);
  const onSelectRef = useRef(onSelectPoint);

  onSelectRef.current = onSelectPoint;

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
    };
  }, []);

  useEffect(() => {
    pickupMarkerRef.current?.setLatLng(pickup);
    dropoffMarkerRef.current?.setLatLng(dropoff);
    lineRef.current?.setLatLngs([pickup, dropoff]);
  }, [pickup, dropoff]);

  useEffect(() => {
    lineRef.current?.setStyle({
      color: isDark ? "#38bdf8" : "#0f172a",
    });
  }, [isDark]);

  return (
    <div
      className={`relative h-[460px] w-full overflow-hidden rounded-xl border ${
        isDark
          ? "dark-map border-slate-800 bg-slate-900"
          : "light-map border-slate-200/80 bg-slate-100"
      }`}
    >
      <div ref={containerRef} className="h-full w-full" />
      <div
        className={`pointer-events-none absolute top-3 right-3 z-[400] flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur ${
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
    </div>
  );
}