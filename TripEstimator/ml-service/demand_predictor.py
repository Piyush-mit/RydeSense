import json
from datetime import datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb


class DemandPredictor:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)

        # 1. Load XGBoost model (CPU inference is fastest for 432-row batches)
        self.model = xgb.XGBRegressor()
        self.model.load_model(self.model_dir / "xgb_demand_predictor.ubj")
        self.model.set_params(device="cpu")

        # 2. Load exact feature column order
        with open(self.model_dir / "demand_feature_cols.json", "r", encoding="utf-8") as f:
            self.feature_cols = json.load(f)

        # 3. Load H3 polygon boundaries for Leaflet
        with open(self.model_dir / "nyc_h3_cells.json", "r", encoding="utf-8") as f:
            cells_meta = json.load(f)
        self.boundary_map = {c["h3_index"]: c["boundary"] for c in cells_meta}

        # 4. Load lookup bundle
        bundle = joblib.load(self.model_dir / "demand_lookups.joblib")
        self.cells_spatial = bundle["cells_spatial"].copy()
        self.global_mean = float(bundle["global_mean"])
        self.cell_mean = bundle["cell_mean"]
        self.cell_hour_mean = bundle["cell_hour_mean"]
        self.cell_wk_hour_mean = bundle["cell_wk_hour_mean"]
        self.cell_dow_hour_stats = bundle["cell_dow_hour_stats"]
        self.neighbor_dow_hour_mean = bundle["neighbor_dow_hour_mean"]
        self.p99_pickups = float(bundle["p99_pickups"])

    def predict_for_datetime(self, dt: datetime) -> dict:
        hour = dt.hour
        dayofweek = dt.weekday()  # 0=Mon ... 6=Sun
        is_weekend = 1 if dayofweek >= 5 else 0
        is_rush_hour = 1 if (is_weekend == 0 and (7 <= hour <= 10 or 16 <= hour <= 20)) else 0
        is_late_night = 1 if (hour >= 23 or hour <= 4) else 0

        hour_sin = float(np.sin(2 * np.pi * hour / 24.0))
        hour_cos = float(np.cos(2 * np.pi * hour / 24.0))
        dow_sin = float(np.sin(2 * np.pi * dayofweek / 7.0))
        dow_cos = float(np.cos(2 * np.pi * dayofweek / 7.0))

        # Start from the 432 static spatial rows
        df = self.cells_spatial.copy()
        df["hour"] = np.int8(hour)
        df["dayofweek"] = np.int8(dayofweek)
        df["is_weekend"] = np.int8(is_weekend)
        df["is_rush_hour"] = np.int8(is_rush_hour)
        df["is_late_night"] = np.int8(is_late_night)
        df["hour_sin"] = np.float32(hour_sin)
        df["hour_cos"] = np.float32(hour_cos)
        df["dow_sin"] = np.float32(dow_sin)
        df["dow_cos"] = np.float32(dow_cos)

        # Merge historical zone & neighbor lookups
        df = df.merge(self.cell_mean, on="h3_index", how="left")
        df = df.merge(self.cell_hour_mean, on=["h3_index", "hour"], how="left")
        df = df.merge(self.cell_wk_hour_mean, on=["h3_index", "is_weekend", "hour"], how="left")
        df = df.merge(self.cell_dow_hour_stats, on=["h3_index", "dayofweek", "hour"], how="left")
        df = df.merge(self.neighbor_dow_hour_mean, on=["h3_index", "dayofweek", "hour"], how="left")

        # Fallback fills (same hierarchy as training)
        df["cell_mean"] = df["cell_mean"].fillna(self.global_mean).astype("float32")
        df["cell_hour_mean"] = df["cell_hour_mean"].fillna(df["cell_mean"]).astype("float32")
        df["cell_wk_hour_mean"] = df["cell_wk_hour_mean"].fillna(df["cell_hour_mean"]).astype("float32")
        df["cell_dow_hour_mean"] = df["cell_dow_hour_mean"].fillna(df["cell_wk_hour_mean"]).astype("float32")
        df["cell_dow_hour_median"] = df["cell_dow_hour_median"].fillna(df["cell_dow_hour_mean"]).astype("float32")
        df["cell_dow_hour_std"] = df["cell_dow_hour_std"].fillna(0.0).astype("float32")
        df["neighbor_dow_hour_mean"] = df["neighbor_dow_hour_mean"].fillna(df["cell_dow_hour_mean"]).astype("float32")

        # Batch predict all 432 hexagons
        preds = np.clip(self.model.predict(df[self.feature_cols]), 0.0, None)

        # Scale intensity to [0, 1] using p99 cap so outliers don't wash out the map
        intensities = np.clip(preds / max(self.p99_pickups, 1.0), 0.0, 1.0)

        cells_out = []
        for h3_idx, lat, lon, pred, intensity in zip(
            df["h3_index"].values,
            df["lat"].values,
            df["lon"].values,
            preds,
            intensities,
        ):
            cells_out.append({
                "h3_index": h3_idx,
                "lat": round(float(lat), 6),
                "lon": round(float(lon), 6),
                "predicted_pickups": round(float(pred), 1),
                "intensity": round(float(intensity), 4),
                "boundary": self.boundary_map[h3_idx],
            })

        return {
            "departure_datetime": dt.isoformat(),
            "total_predicted_pickups": round(float(preds.sum()), 0),
            "max_hex_pickups": round(float(preds.max()), 1),
            "p99_cap": round(self.p99_pickups, 1),
            "cell_count": len(cells_out),
            "cells": cells_out,
        }