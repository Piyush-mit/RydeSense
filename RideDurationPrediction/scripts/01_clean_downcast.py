import os
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

INPUT_PATH = r"C:\System\newProject\archives\cleaned_2016\duration_prediction_dataset.parquet"
OUTPUT_PATH = r"C:\System\newProject\archives\cleaned_2016\01_cleaned.parquet"

INT8_COLS = [
    "passenger_count",
    "pickup_hour",
    "pickup_day",
    "pickup_day_of_week",
    "pickup_month",
    "is_weekend",
    "is_rush_hour",
]

FLOAT32_COLS = [
    "pickup_latitude",
    "pickup_longitude",
    "dropoff_latitude",
    "dropoff_longitude",
    "haversine_distance",
    "pickup_hour_sin",
    "pickup_hour_cos",
    "trip_duration_minutes",
    "bearing_sin",
    "bearing_cos",
]

def clean_chunk(df: pd.DataFrame) -> pd.DataFrame:
    # 1. Remove exact duplicates within chunk
    df = df.drop_duplicates()

    # 2. Implied straight-line speed (distance units per hour)
    implied_speed = df["haversine_distance"] / (df["trip_duration_minutes"] / 60.0)

    # 3. Noise filters
    mask = (
        df["trip_duration_minutes"].between(1.0, 180.0)
        & df["haversine_distance"].between(0.05, 100.0)
        & implied_speed.between(1.0, 100.0)
        & df["pickup_latitude"].between(40.45, 41.05)
        & df["dropoff_latitude"].between(40.45, 41.05)
        & df["pickup_longitude"].between(-74.30, -73.65)
        & df["dropoff_longitude"].between(-74.30, -73.65)
    )
    df = df.loc[mask].copy()

    # 4. Downcast types
    for col in INT8_COLS:
        df[col] = df[col].astype(np.int8)
    for col in FLOAT32_COLS:
        df[col] = df[col].astype(np.float32)

    return df

def main():
    pf = pq.ParquetFile(INPUT_PATH)
    writer = None
    total_in = 0
    total_out = 0

    for i in range(pf.num_row_groups):
        chunk = pf.read_row_group(i).to_pandas()
        total_in += len(chunk)

        cleaned = clean_chunk(chunk)
        total_out += len(cleaned)

        table = pa.Table.from_pandas(cleaned, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(OUTPUT_PATH, table.schema, compression="zstd")
        writer.write_table(table)

        if (i + 1) % 50 == 0 or (i + 1) == pf.num_row_groups:
            print(f"Processed {i + 1}/{pf.num_row_groups} row groups | Kept: {total_out:,}/{total_in:,}")

    if writer:
        writer.close()

    size_mb = os.path.getsize(OUTPUT_PATH) / (1024 ** 2)
    print(f"\nDone! Saved to {OUTPUT_PATH}")
    print(f"Dropped {total_in - total_out:,} noisy rows ({(1 - total_out/total_in)*100:.2f}%)")
    print(f"New File Size: {size_mb:.2f} MB")

if __name__ == "__main__":
    main()