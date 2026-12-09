export interface ScheduleSlot {
  time: string;
  hour_float: number;
  fare_usd: number;
  duration_min: number;
  fare_diff_usd: number;
  duration_diff_min: number;
}

export interface TripEstimateResponse {
  requested: {
    departure_time: string;
    fare_usd: number;
    duration_min: number;
  };
  best_time: {
    cheapest: ScheduleSlot;
    fastest: ScheduleSlot;
  };
  schedule: ScheduleSlot[];
}

export interface DemandCell {
  h3_index: string;
  lat: number;
  lon: number;
  predicted_pickups: number;
  intensity: number; // 0.0 to 1.0
  boundary: [number, number][]; // Array of [lat, lon] pairs
}

export interface DemandResponse {
  departure_datetime: string;
  total_predicted_pickups: number;
  max_hex_pickups: number;
  p99_cap: number;
  cell_count: number;
  cells: DemandCell[];
}