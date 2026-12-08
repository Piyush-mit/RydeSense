from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from features import build_fare_features, build_duration_features

FARE_MODEL_PATH = Path(r"C:\System\project\PricePrediction\models\xgb_fare_predictor.ubj")
DUR_DIR = Path(r"C:\System\project\RideDurationPrediction\archives\cleaned_2016\models")

W_L1 = 0.50  # xgboost_oof_mae.json (raw minutes)
W_L2 = 0.50  # xgboost_oof_rmse.json (log1p minutes)


class TripPredictor:
    def __init__(self) -> None:
        self.fare_model = xgb.XGBRegressor()
        self.fare_model.load_model(FARE_MODEL_PATH)

        self.dur_mae_model = xgb.XGBRegressor()
        self.dur_mae_model.load_model(DUR_DIR / "xgboost_oof_mae.json")

        self.dur_rmse_model = xgb.XGBRegressor()
        self.dur_rmse_model.load_model(DUR_DIR / "xgboost_oof_rmse.json")

        self.kmeans = joblib.load(DUR_DIR / "kmeans_80.joblib")
        self.speed_lookups = joblib.load(DUR_DIR / "speed_lookups.joblib")

    def _predict_batch(
        self,
        p_lat: float,
        p_lon: float,
        d_lat: float,
        d_lon: float,
        timestamps: pd.DatetimeIndex,
        passenger_count: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        # 1. Fare prediction ($)
        X_fare = build_fare_features(p_lat, p_lon, d_lat, d_lon, timestamps)
        fares = np.clip(self.fare_model.predict(X_fare).astype(np.float32), 2.50, None)

        # 2. Duration prediction (minutes)
        X_dur = build_duration_features(
            p_lat, p_lon, d_lat, d_lon, timestamps, passenger_count, self.kmeans, self.speed_lookups
        )

        # L1 (MAE) predicts raw minutes directly
        pred_l1 = self.dur_mae_model.predict(X_dur).astype(np.float32)
        dur_l1 = np.clip(pred_l1, 0.5, 180.0)

        # L2 (RMSE) predicts log1p(minutes)
        pred_l2 = self.dur_rmse_model.predict(X_dur).astype(np.float32)
        dur_l2 = np.expm1(np.clip(pred_l2, 0.0, 6.0))

        # 50/50 blend in minutes
        durations_min = np.clip(W_L1 * dur_l1 + W_L2 * dur_l2, 0.5, 180.0)

        return fares, durations_min

    def estimate_trip(
        self,
        pickup_lat: float,
        pickup_lon: float,
        dropoff_lat: float,
        dropoff_lon: float,
        departure_datetime: str,
        passenger_count: int = 1,
        step_minutes: int = 30,
    ) -> dict:
        req_ts = pd.Timestamp(departure_datetime)
        day_start = req_ts.normalize()
        all_slots = pd.date_range(
            day_start, day_start + pd.Timedelta(hours=23, minutes=59), freq=f"{step_minutes}min"
        )

        # Batch requested timestamp + full 24h schedule in one pass
        combined_ts = pd.DatetimeIndex([req_ts]).append(all_slots)
        fares, durations = self._predict_batch(
            pickup_lat, pickup_lon, dropoff_lat, dropoff_lon, combined_ts, passenger_count
        )

        req_fare = round(float(fares[0]), 2)
        req_dur = round(float(durations[0]), 1)

        day_fares = fares[1:]
        day_durs = durations[1:]

        schedule = [
            {
                "time": ts.strftime("%H:%M"),
                "hour_float": round(ts.hour + ts.minute / 60.0, 2),
                "fare_usd": round(float(f), 2),
                "duration_min": round(float(d), 1),
                "fare_diff_usd": round(float(f) - req_fare, 2),
                "duration_diff_min": round(float(d) - req_dur, 1),
            }
            for ts, f, d in zip(all_slots, day_fares, day_durs)
        ]

        cheapest = min(schedule, key=lambda x: x["fare_usd"])
        fastest = min(schedule, key=lambda x: x["duration_min"])

        return {
            "requested": {
                "departure_time": req_ts.isoformat(),
                "fare_usd": req_fare,
                "duration_min": req_dur,
            },
            "best_time": {
                "cheapest": cheapest,
                "fastest": fastest,
            },
            "schedule": schedule,
        }