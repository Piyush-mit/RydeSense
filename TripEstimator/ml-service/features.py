import numpy as np
import pandas as pd

# Exact feature order for xgb_fare_predictor.ubj (24 features)
FARE_FEATURE_COLS = [
    "pickup_latitude", "pickup_longitude", "dropoff_latitude", "dropoff_longitude",
    "haversine_mi", "manhattan_mi", "delta_lat", "delta_lon", "bearing",
    "pickup_dist_jfk", "dropoff_dist_jfk",
    "pickup_dist_lga", "dropoff_dist_lga",
    "pickup_dist_ewr", "dropoff_dist_ewr",
    "pickup_rot_x", "pickup_rot_y", "dropoff_rot_x", "dropoff_rot_y",
    "hour_float", "hour_sin", "hour_cos", "dayofweek", "is_weekend",
]

# Exact feature order for xgboost_oof_mae.json & xgboost_oof_rmse.json (33 features)
DURATION_FEATURE_COLS = [
    "pickup_latitude", "pickup_longitude", "dropoff_latitude", "dropoff_longitude",
    "haversine_distance", "passenger_count",
    "pickup_hour", "pickup_day", "pickup_day_of_week", "is_weekend", "is_rush_hour",
    "pickup_hour_sin", "pickup_hour_cos",
    "bearing_sin", "bearing_cos", "manhattan_distance_km",
    "pickup_lat_rot29", "pickup_lon_rot29", "dropoff_lat_rot29", "dropoff_lon_rot29",
    "rot_delta_lat", "rot_delta_lon",
    "pickup_dist_jfk_km", "dropoff_dist_jfk_km",
    "pickup_dist_lga_km", "dropoff_dist_lga_km",
    "pickup_dist_ewr_km", "dropoff_dist_ewr_km",
    "pickup_cluster", "dropoff_cluster", "grid_ratio",
    "oof_route_hour_speed", "oof_zone_hour_speed",
]

AIRPORTS = {
    "jfk": (np.float32(40.6413), np.float32(-73.7781)),
    "lga": (np.float32(40.7769), np.float32(-73.8740)),
    "ewr": (np.float32(40.6895), np.float32(-74.1745)),
}


def haversine_f32(lat1, lon1, lat2, lon2, radius: float):
    R = np.float32(radius)
    phi1 = np.radians(lat1, dtype=np.float32)
    phi2 = np.radians(lat2, dtype=np.float32)
    dphi = np.radians(lat2 - lat1, dtype=np.float32)
    dlambda = np.radians(lon2 - lon1, dtype=np.float32)
    a = np.sin(dphi / 2.0) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2.0) ** 2
    return (2.0 * R * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))).astype("float32")


def bearing_deg_f32(lat1, lon1, lat2, lon2):
    phi1 = np.radians(lat1, dtype=np.float32)
    phi2 = np.radians(lat2, dtype=np.float32)
    dlambda = np.radians(lon2 - lon1, dtype=np.float32)
    y = np.sin(dlambda) * np.cos(phi2)
    x = np.cos(phi1) * np.sin(phi2) - np.sin(phi1) * np.cos(phi2) * np.cos(dlambda)
    return np.degrees(np.arctan2(y, x)).astype("float32")


def rotate_manhattan_centered_f32(lat, lon, angle_deg=-29.0):
    theta = np.float32(np.radians(angle_deg))
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    x = lon - np.float32(-73.98)
    y = lat - np.float32(40.75)
    return (x * cos_t - y * sin_t).astype("float32"), (x * sin_t + y * cos_t).astype("float32")


def rotate_29_raw_f32(lat, lon, angle_deg=29.0):
    theta = np.float32(np.radians(angle_deg))
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    lat_rot = (lat * cos_t - lon * sin_t).astype("float32")
    lon_rot = (lat * sin_t + lon * cos_t).astype("float32")
    return lat_rot, lon_rot


def build_fare_features(
    p_lat: float, p_lon: float, d_lat: float, d_lon: float, timestamps: pd.DatetimeIndex
) -> pd.DataFrame:
    n = len(timestamps)
    p_lat_arr = np.full(n, p_lat, dtype=np.float32)
    p_lon_arr = np.full(n, p_lon, dtype=np.float32)
    d_lat_arr = np.full(n, d_lat, dtype=np.float32)
    d_lon_arr = np.full(n, d_lon, dtype=np.float32)

    df = pd.DataFrame({
        "pickup_latitude": p_lat_arr,
        "pickup_longitude": p_lon_arr,
        "dropoff_latitude": d_lat_arr,
        "dropoff_longitude": d_lon_arr,
    })

    df["haversine_mi"] = haversine_f32(p_lat_arr, p_lon_arr, d_lat_arr, d_lon_arr, radius=3958.8)
    df["manhattan_mi"] = (
        haversine_f32(p_lat_arr, p_lon_arr, d_lat_arr, p_lon_arr, radius=3958.8)
        + haversine_f32(p_lat_arr, p_lon_arr, p_lat_arr, d_lon_arr, radius=3958.8)
    ).astype("float32")
    df["delta_lat"] = (d_lat_arr - p_lat_arr).astype("float32")
    df["delta_lon"] = (d_lon_arr - p_lon_arr).astype("float32")
    df["bearing"] = bearing_deg_f32(p_lat_arr, p_lon_arr, d_lat_arr, d_lon_arr)

    for code, (a_lat, a_lon) in AIRPORTS.items():
        df[f"pickup_dist_{code}"] = haversine_f32(p_lat_arr, p_lon_arr, a_lat, a_lon, radius=3958.8)
        df[f"dropoff_dist_{code}"] = haversine_f32(d_lat_arr, d_lon_arr, a_lat, a_lon, radius=3958.8)

    df["pickup_rot_x"], df["pickup_rot_y"] = rotate_manhattan_centered_f32(p_lat_arr, p_lon_arr)
    df["dropoff_rot_x"], df["dropoff_rot_y"] = rotate_manhattan_centered_f32(d_lat_arr, d_lon_arr)

    hour_float = (timestamps.hour + timestamps.minute / 60.0).to_numpy(dtype=np.float32)
    df["hour_float"] = hour_float
    df["hour_sin"] = np.sin(2.0 * np.pi * hour_float / 24.0).astype("float32")
    df["hour_cos"] = np.cos(2.0 * np.pi * hour_float / 24.0).astype("float32")
    df["dayofweek"] = timestamps.dayofweek.to_numpy(dtype=np.int8)
    df["is_weekend"] = (df["dayofweek"] >= 5).astype("int8")

    return df[FARE_FEATURE_COLS]


def build_duration_features(
    p_lat: float,
    p_lon: float,
    d_lat: float,
    d_lon: float,
    timestamps: pd.DatetimeIndex,
    passenger_count: int,
    kmeans,
    speed_lookups: dict,
) -> pd.DataFrame:
    n = len(timestamps)
    p_lat_arr = np.full(n, p_lat, dtype=np.float32)
    p_lon_arr = np.full(n, p_lon, dtype=np.float32)
    d_lat_arr = np.full(n, d_lat, dtype=np.float32)
    d_lon_arr = np.full(n, d_lon, dtype=np.float32)

    # Spatial distances (km)
    hav_km = haversine_f32(p_lat_arr, p_lon_arr, d_lat_arr, d_lon_arr, radius=6371.0)
    man_km = (
        haversine_f32(p_lat_arr, p_lon_arr, d_lat_arr, p_lon_arr, radius=6371.0)
        + haversine_f32(p_lat_arr, p_lon_arr, p_lat_arr, d_lon_arr, radius=6371.0)
    ).astype("float32")

    bearing_rad = np.radians(bearing_deg_f32(p_lat_arr, p_lon_arr, d_lat_arr, d_lon_arr), dtype=np.float32)
    p_lat_rot, p_lon_rot = rotate_29_raw_f32(p_lat_arr, p_lon_arr)
    d_lat_rot, d_lon_rot = rotate_29_raw_f32(d_lat_arr, d_lon_arr)

    # KMeans clusters (expects [lat, lon])
    p_cluster = int(kmeans.predict(np.array([[p_lat, p_lon]], dtype=np.float32))[0])
    d_cluster = int(kmeans.predict(np.array([[d_lat, d_lon]], dtype=np.float32))[0])

    # Temporal features
    hours = timestamps.hour.to_numpy(dtype=np.int8)
    days = timestamps.day.to_numpy(dtype=np.int8)
    dows = timestamps.dayofweek.to_numpy(dtype=np.int8)
    is_weekend = (dows >= 5).astype("int8")
    is_rush = ((dows < 5) & (((hours >= 7) & (hours <= 9)) | ((hours >= 16) & (hours <= 19)))).astype("int8")

    # OOF speed lookups
    global_speed = float(speed_lookups["global_mean_speed"])
    route_map = speed_lookups["route_hour"]
    zone_map = speed_lookups["zone_hour"]

    zone_speeds = np.array(
        [zone_map.get((p_cluster, int(h)), global_speed) for h in hours], dtype=np.float32
    )
    route_speeds = np.array(
        [route_map.get((p_cluster, d_cluster, int(h)), float(zs)) for h, zs in zip(hours, zone_speeds)],
        dtype=np.float32,
    )

    df = pd.DataFrame({
        "pickup_latitude": p_lat_arr,
        "pickup_longitude": p_lon_arr,
        "dropoff_latitude": d_lat_arr,
        "dropoff_longitude": d_lon_arr,
        "haversine_distance": hav_km,
        "passenger_count": np.full(n, passenger_count, dtype=np.int8),
        "pickup_hour": hours,
        "pickup_day": days,
        "pickup_day_of_week": dows,
        "is_weekend": is_weekend,
        "is_rush_hour": is_rush,
        "pickup_hour_sin": np.sin(2.0 * np.pi * hours / 24.0).astype("float32"),
        "pickup_hour_cos": np.cos(2.0 * np.pi * hours / 24.0).astype("float32"),
        "bearing_sin": np.sin(bearing_rad).astype("float32"),
        "bearing_cos": np.cos(bearing_rad).astype("float32"),
        "manhattan_distance_km": man_km,
        "pickup_lat_rot29": p_lat_rot,
        "pickup_lon_rot29": p_lon_rot,
        "dropoff_lat_rot29": d_lat_rot,
        "dropoff_lon_rot29": d_lon_rot,
        "rot_delta_lat": (d_lat_rot - p_lat_rot).astype("float32"),
        "rot_delta_lon": (d_lon_rot - p_lon_rot).astype("float32"),
        "pickup_cluster": np.full(n, p_cluster, dtype=np.int32),
        "dropoff_cluster": np.full(n, d_cluster, dtype=np.int32),
        "grid_ratio": (man_km / np.maximum(hav_km, np.float32(1e-5))).astype("float32"),
        "oof_route_hour_speed": route_speeds,
        "oof_zone_hour_speed": zone_speeds,
    })

    for code, (a_lat, a_lon) in AIRPORTS.items():
        df[f"pickup_dist_{code}_km"] = haversine_f32(p_lat_arr, p_lon_arr, a_lat, a_lon, radius=6371.0)
        df[f"dropoff_dist_{code}_km"] = haversine_f32(d_lat_arr, d_lon_arr, a_lat, a_lon, radius=6371.0)

    return df[DURATION_FEATURE_COLS]