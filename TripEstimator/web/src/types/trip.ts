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