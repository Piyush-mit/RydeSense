import os
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

INPUT_PATH = r"C:\System\newProject\archives\cleaned_2016\01_cleaned.parquet"
OUTPUT_PATH = r"C:\System\newProject\archives\cleaned_2016\02_features.parquet"

# 29 degrees in radians (Manhattan grid tilt)
THETA = np.radians(29.0)
COS_T = np.float32(np.cos(THETA))
SIN_T = np.float32(np.sin(THETA))

# NYC Major Airports (lat, lon)
AIRPORTS = {
    "jfk": (40.6413, -73.7781),
    "lga": (40.7769, -73.8740),
    "ewr": (40.6895, -74.1745),
}

def haversine_km(lat1, lon1, lat2, lon2):
    R = np.float32(6371.0)
    lat1_r, lon1_r = np.radians(lat1), np.radians(lon1)
    lat2_r, lon2_r = np.radians(lat2), np.radians(lon2)
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlon / 2.0) ** 2
    return (2.0 * R * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))).astype(np.float32)

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    p_lat = df["pickup_latitude"].values
    p_lon = df["pickup_longitude"].values
    d_lat = df["dropoff_latitude"].values
    d_lon = df["dropoff_longitude"].values

    # 1. Manhattan (L1) distance in km (lat-only leg + lon-only leg)
    lat_dist = haversine_km(p_lat, p_lon, d_lat, p_lon)
    lon_dist = haversine_km(p_lat, p_lon, p_lat, d_lon)
    df["manhattan_distance_km"] = (lat_dist + lon_dist).astype(np.float32)

    # 2. 29-degree rotated coordinates (aligned to Manhattan grid)
    df["pickup_lat_rot29"] = (p_lat * COS_T - p_lon * SIN_T).astype(np.float32)
    df["pickup_lon_rot29"] = (p_lat * SIN_T + p_lon * COS_T).astype(np.float32)
    df["dropoff_lat_rot29"] = (d_lat * COS_T - d_lon * SIN_T).astype(np.float32)
    df["dropoff_lon_rot29"] = (d_lat * SIN_T + d_lon * COS_T).astype(np.float32)

    # Rotated coordinate deltas (grid-aligned movement)
    df["rot_delta_lat"] = np.abs(df["dropoff_lat_rot29"] - df["pickup_lat_rot29"]).astype(np.float32)
    df["rot_delta_lon"] = np.abs(df["dropoff_lon_rot29"] - df["pickup_lon_rot29"]).astype(np.float32)

    # 3. Distances to JFK, LGA, EWR (pickup & dropoff)
    for name, (a_lat, a_lon) in AIRPORTS.items():
        df[f"pickup_dist_{name}_km"] = haversine_km(p_lat, p_lon, a_lat, a_lon)
        df[f"dropoff_dist_{name}_km"] = haversine_km(d_lat, d_lon, a_lat, a_lon)

    return df

def main():
    pf = pq.ParquetFile(INPUT_PATH)
    writer = None

    for i in range(pf.num_row_groups):
        chunk = pf.read_row_group(i).to_pandas()
        chunk = engineer_features(chunk)

        table = pa.Table.from_pandas(chunk, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(OUTPUT_PATH, table.schema, compression="zstd")
        writer.write_table(table)

        if (i + 1) % 50 == 0 or (i + 1) == pf.num_row_groups:
            print(f"Engineered {i + 1}/{pf.num_row_groups} row groups")

    if writer:
        writer.close()

    size_mb = os.path.getsize(OUTPUT_PATH) / (1024 ** 2)
    print(f"\nDone! Saved engineered dataset to {OUTPUT_PATH} ({size_mb:.2f} MB)")

if __name__ == "__main__":
    main()