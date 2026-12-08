import time
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

DATASET_DIR = Path(r"C:\System\PricePrediction\dataset")
OUTPUT_FILE = DATASET_DIR / "yellow_tripdata_2016_q1.parquet"
CHUNK_SIZE = 1_000_000

# Keep pre-trip features + target + 3 columns useful strictly for EDA diagnostics
USE_COLS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "pickup_longitude",
    "pickup_latitude",
    "dropoff_longitude",
    "dropoff_latitude",
    "RatecodeID",
    "fare_amount",
]

# Explicit PyArrow schema ensures consistent dtypes across all chunks and files
ARROW_SCHEMA = pa.schema([
    ("tpep_pickup_datetime", pa.timestamp("s")),
    ("tpep_dropoff_datetime", pa.timestamp("s")),
    ("passenger_count", pa.int8()),
    ("trip_distance", pa.float32()),
    ("pickup_longitude", pa.float32()),
    ("pickup_latitude", pa.float32()),
    ("dropoff_longitude", pa.float32()),
    ("dropoff_latitude", pa.float32()),
    ("RatecodeID", pa.int8()),
    ("fare_amount", pa.float32()),
])

DTYPES = {
    "passenger_count": "int8",
    "trip_distance": "float32",
    "pickup_longitude": "float32",
    "pickup_latitude": "float32",
    "dropoff_longitude": "float32",
    "dropoff_latitude": "float32",
    "RatecodeID": "int8",
    "fare_amount": "float32",
}


def main() -> None:
    csv_files = sorted(DATASET_DIR.glob("yellow_tripdata_2016-*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No matching CSV files found in {DATASET_DIR}")

    start_time = time.time()
    total_rows = 0

    with pq.ParquetWriter(
        OUTPUT_FILE,
        schema=ARROW_SCHEMA,
        compression="zstd",
        compression_level=3,
    ) as writer:
        for csv_path in csv_files:
            print(f"Processing {csv_path.name}...")
            file_rows = 0

            reader = pd.read_csv(
                csv_path,
                usecols=USE_COLS,
                dtype=DTYPES,
                chunksize=CHUNK_SIZE,
            )

            for chunk in reader:
                # Parse timestamps to second precision
                chunk["tpep_pickup_datetime"] = pd.to_datetime(
                    chunk["tpep_pickup_datetime"], format="%Y-%m-%d %H:%M:%S"
                ).astype("datetime64[s]")
                chunk["tpep_dropoff_datetime"] = pd.to_datetime(
                    chunk["tpep_dropoff_datetime"], format="%Y-%m-%d %H:%M:%S"
                ).astype("datetime64[s]")

                # Enforce column order matching ARROW_SCHEMA
                chunk = chunk[USE_COLS]

                table = pa.Table.from_pandas(
                    chunk, schema=ARROW_SCHEMA, preserve_index=False
                )
                writer.write_table(table)

                file_rows += len(chunk)
                total_rows += len(chunk)

            print(f"  -> Done: {file_rows:,} rows written.")

    elapsed = time.time() - start_time
    size_mb = OUTPUT_FILE.stat().st_size / (1024 ** 2)
    print("\n" + "=" * 60)
    print(f"Parquet file created : {OUTPUT_FILE}")
    print(f"Total rows           : {total_rows:,}")
    print(f"File size            : {size_mb:.2f} MB")
    print(f"Elapsed time         : {elapsed:.1f} seconds")
    print("=" * 60)


if __name__ == "__main__":
    main()