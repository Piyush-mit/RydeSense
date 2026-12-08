import os
import pandas as pd
import pyarrow.parquet as pq

FILE_PATH = r"C:\System\newProject\archives\cleaned_2016\duration_prediction_dataset.parquet"

# Prevent pandas from truncating output
pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
pd.set_option("display.width", 1000)
pd.set_option("display.max_colwidth", 50)

def inspect_parquet(path: str):
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return

    file_size_mb = os.path.getsize(path) / (1024 ** 2)
    pf = pq.ParquetFile(path)
    
    print("=" * 60)
    print("1. FILE & SHAPE OVERVIEW")
    print("=" * 60)
    print(f"File Size   : {file_size_mb:.2f} MB")
    print(f"Total Rows  : {pf.metadata.num_rows:,}")
    print(f"Total Cols  : {pf.metadata.num_columns}")
    print(f"Row Groups  : {pf.num_row_groups}")

    df = pd.read_parquet(path)
    mem_mb = df.memory_usage(deep=True).sum() / (1024 ** 2)
    print(f"RAM Usage   : {mem_mb:.2f} MB")
    print(f"Exact Dupes : {df.duplicated().sum():,} rows")

    print("\n" + "=" * 60)
    print("2. SCHEMA, NULLS & CARDINALITY")
    print("=" * 60)
    summary = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "null_count": df.isna().sum(),
        "null_pct": (df.isna().mean() * 100).round(2),
        "n_unique": df.nunique(dropna=True),
    })
    print(summary)

    print("\n" + "=" * 60)
    print("3. NUMERIC COLUMNS SUMMARY (with 1% & 99% for outliers)")
    print("=" * 60)
    num_cols = df.select_dtypes(include=["number"]).columns
    if len(num_cols) > 0:
        num_stats = df[num_cols].describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.99]).T
        num_stats["zeros"] = (df[num_cols] == 0).sum()
        num_stats["negatives"] = (df[num_cols] < 0).sum()
        num_stats["skew"] = df[num_cols].skew().round(2)
        print(num_stats[["min", "1%", "50%", "mean", "99%", "max", "zeros", "negatives", "skew"]])
    else:
        print("No numeric columns found.")

    print("\n" + "=" * 60)
    print("4. DATETIME COLUMNS RANGE")
    print("=" * 60)
    dt_cols = df.select_dtypes(include=["datetime", "datetimetz"]).columns
    if len(dt_cols) > 0:
        for col in dt_cols:
            print(f"{col}: {df[col].min()}  -->  {df[col].max()}")
    else:
        print("No datetime columns found.")

    print("\n" + "=" * 60)
    print("5. CATEGORICAL / OBJECT / BOOL TOP 5 VALUES")
    print("=" * 60)
    cat_cols = df.select_dtypes(include=["object", "category", "string", "bool"]).columns
    if len(cat_cols) > 0:
        for col in cat_cols:
            top_vals = df[col].value_counts(dropna=False).head(5).to_dict()
            print(f"{col} (unique={df[col].nunique()}): {top_vals}")
    else:
        print("No categorical/object columns found.")

    print("\n" + "=" * 60)
    print("6. SAMPLE ROWS (First 3 rows transposed)")
    print("=" * 60)
    print(df.head(3).T)

if __name__ == "__main__":
    inspect_parquet(FILE_PATH)