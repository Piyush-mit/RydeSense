"use client";

import {
  ResponsiveContainer,
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from "recharts";
import type { ScheduleSlot } from "@/types/trip";

interface Props {
  schedule: ScheduleSlot[];
  requestedTimeLabel: string;
  isDark: boolean;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: ScheduleSlot }>;
  label?: string;
  isDark: boolean;
}

function CustomTooltip({ active, payload, label, isDark }: CustomTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  const slot = payload[0].payload;

  const formatDiff = (val: number, unit: "$" | "min") => {
    if (Math.abs(val) < 0.01) return "Selected time";
    const sign = val > 0 ? "+" : "-";
    const abs = Math.abs(val).toFixed(unit === "$" ? 2 : 1);
    return unit === "$" ? `${sign}$${abs}` : `${sign}${abs} min`;
  };

  return (
    <div
      className={`rounded-xl border p-3 text-xs shadow-lg backdrop-blur ${
        isDark
          ? "border-slate-700 bg-slate-900/95 text-slate-200"
          : "border-slate-200 bg-white/95 text-slate-900"
      }`}
    >
      <div
        className={`mb-2 border-b pb-1.5 font-semibold ${
          isDark ? "border-slate-800 text-white" : "border-slate-100 text-slate-900"
        }`}
      >
        Departure at {label}
      </div>
      <div className="space-y-1.5">
        <div className="flex items-center justify-between gap-6">
          <span className={`flex items-center gap-1.5 ${isDark ? "text-slate-400" : "text-slate-600"}`}>
            <span className={`h-2 w-2 rounded-full ${isDark ? "bg-sky-400" : "bg-slate-900"}`} />
            Est. Fare
          </span>
          <div className="text-right">
            <span className={`font-semibold ${isDark ? "text-white" : "text-slate-900"}`}>
              ${slot.fare_usd.toFixed(2)}
            </span>
            <span
              className={`ml-1.5 text-[11px] font-medium ${
                slot.fare_diff_usd < 0
                  ? "text-emerald-500"
                  : slot.fare_diff_usd > 0
                  ? "text-rose-500"
                  : "text-slate-400"
              }`}
            >
              ({formatDiff(slot.fare_diff_usd, "$")})
            </span>
          </div>
        </div>
        <div className="flex items-center justify-between gap-6">
          <span className={`flex items-center gap-1.5 ${isDark ? "text-slate-400" : "text-slate-600"}`}>
            <span className="h-2 w-2 rounded-full bg-amber-400" />
            Duration
          </span>
          <div className="text-right">
            <span className={`font-semibold ${isDark ? "text-white" : "text-slate-900"}`}>
              {slot.duration_min.toFixed(1)} min
            </span>
            <span
              className={`ml-1.5 text-[11px] font-medium ${
                slot.duration_diff_min < 0
                  ? "text-emerald-500"
                  : slot.duration_diff_min > 0
                  ? "text-rose-500"
                  : "text-slate-400"
              }`}
            >
              ({formatDiff(slot.duration_diff_min, "min")})
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function FareDurationChart({ schedule, requestedTimeLabel, isDark }: Props) {
  const fareStroke = isDark ? "#38bdf8" : "#0f172a";
  const durStroke = isDark ? "#fbbf24" : "#f59e0b";
  const gridStroke = isDark ? "#1e293b" : "#f1f5f9";
  const axisTick = isDark ? "#94a3b8" : "#64748b";

  return (
    <div className="h-[340px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={schedule} margin={{ top: 16, right: 12, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="fareGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={fareStroke} stopOpacity={isDark ? 0.22 : 0.14} />
              <stop offset="95%" stopColor={fareStroke} stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={gridStroke} />
          <XAxis
            dataKey="time"
            interval={3}
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 11, fill: axisTick }}
            dy={8}
          />
          <YAxis
            yAxisId="fare"
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) => `$${v}`}
            tick={{ fontSize: 11, fill: fareStroke }}
            width={48}
          />
          <YAxis
            yAxisId="dur"
            orientation="right"
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) => `${v}m`}
            tick={{ fontSize: 11, fill: durStroke }}
            width={46}
          />
          <Tooltip content={<CustomTooltip isDark={isDark} />} />
          <ReferenceLine
            x={requestedTimeLabel}
            yAxisId="fare"
            stroke="#f43f5e"
            strokeDasharray="4 4"
            strokeWidth={1.5}
            label={{
              value: "Selected",
              position: "top",
              fill: "#f43f5e",
              fontSize: 11,
              fontWeight: 600,
            }}
          />
          <Area
            yAxisId="fare"
            type="monotone"
            dataKey="fare_usd"
            stroke={fareStroke}
            strokeWidth={2.25}
            fill="url(#fareGradient)"
            activeDot={{ r: 5, fill: fareStroke, stroke: isDark ? "#0f172a" : "#fff", strokeWidth: 2 }}
          />
          <Line
            yAxisId="dur"
            type="monotone"
            dataKey="duration_min"
            stroke={durStroke}
            strokeWidth={2.25}
            dot={false}
            activeDot={{ r: 5, fill: durStroke, stroke: isDark ? "#0f172a" : "#fff", strokeWidth: 2 }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}