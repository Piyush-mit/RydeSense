import sys
from pathlib import Path
import numpy as np
import pandas as pd

DATASET_DIR = Path(r"C:\System\PricePrediction\dataset")
REPORT_PATH = DATASET_DIR / "audit_report.txt"
DISGUISED_NULLS = {"", "na", "n/a", "null", "none", "nan", "-", "--", "?"}


class Tee:
    """Writes output to both console and a report file."""
    def __init__(self, *files):
        self.files = files

    def write(self, obj):
        for f in self.files:
            f.write(obj)

    def flush(self):
        for f in self.files:
            f.flush()


def load_csv_safe(path: Path) -> pd.DataFrame:
    for enc in ("utf-8", "utf-8-sig", "latin1"):
        try:
            return pd.read_csv(path, encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path.name} with standard encodings.")


def audit_dataframe(name: str, df: pd.DataFrame, file_size_mb: float) -> None:
    print("=" * 80)
    print(f"FILE: {name}")
    print("=" * 80)
    mem_mb = df.memory_usage(deep=True).sum() / (1024 ** 2)
    dup_count = df.duplicated().sum()
    dup_pct = (dup_count / len(df) * 100) if len(df) else 0.0

    print(f"File Size : {file_size_mb:.2f} MB | Memory Usage : {mem_mb:.2f} MB")
    print(f"Shape     : {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Duplicates: {dup_count:,} exact duplicate rows ({dup_pct:.2f}%)\n")

    # 1. Schema, Missingness & Disguised Nulls
    print("--- 1. SCHEMA & MISSING VALUES ---")
    schema_rows = []
    for col in df.columns:
        s = df[col]
        null_cnt = s.isna().sum()
        null_pct = (null_cnt / len(df) * 100) if len(df) else 0.0
        n_unique = s.nunique(dropna=True)

        disguised_cnt = 0
        whitespace_issues = 0
        if s.dtype == "object" or str(s.dtype) == "string":
            s_str = s.dropna().astype(str)
            disguised_cnt = s_str.str.strip().str.lower().isin(DISGUISED_NULLS).sum()
            whitespace_issues = (s_str != s_str.str.strip()).sum()

        samples = s.dropna().unique()[:3].tolist()
        schema_rows.append({
            "column": col,
            "dtype": str(s.dtype),
            "nulls": f"{null_cnt:,} ({null_pct:.1f}%)",
            "disguised_nulls": disguised_cnt,
            "ws_issues": whitespace_issues,
            "nunique": n_unique,
            "sample_values": str(samples)[:50],
        })
    print(pd.DataFrame(schema_rows).to_string(index=False))
    print()

    # 2. Numeric Columns Summary
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if num_cols:
        print("--- 2. NUMERIC COLUMNS SUMMARY ---")
        num_rows = []
        for col in num_cols:
            s = df[col].dropna()
            if s.empty:
                continue
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            outliers = ((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()
            num_rows.append({
                "column": col,
                "min": round(s.min(), 4),
                "p50(med)": round(s.median(), 4),
                "mean": round(s.mean(), 4),
                "max": round(s.max(), 4),
                "std": round(s.std(), 4),
                "skew": round(s.skew(), 2),
                "zeros": int((s == 0).sum()),
                "negatives": int((s < 0).sum()),
                "iqr_outliers": int(outliers),
            })
        print(pd.DataFrame(num_rows).to_string(index=False))
        print()

    # 3. Categorical / Object Columns Summary
    cat_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()
    if cat_cols:
        print("--- 3. CATEGORICAL / TEXT COLUMNS (TOP 5 VALUES) ---")
        for col in cat_cols:
            s = df[col].dropna()
            n_unique = s.nunique()
            top_vals = s.value_counts().head(5)
            formatted_top = ", ".join(
                f"{repr(k)}: {v:,} ({v / len(df) * 100:.1f}%)" for k, v in top_vals.items()
            )
            print(f"  {col} (unique={n_unique:,}): {formatted_top}")

            # Check if column looks like a date/timestamp
            if n_unique > 0 and s.dtype == "object":
                sample_parsed = pd.to_datetime(s.head(100), errors="coerce", format="mixed")
                if sample_parsed.notna().mean() > 0.8:
                    full_parsed = pd.to_datetime(s, errors="coerce", format="mixed")
                    print(f"    -> [Date-like] Range: {full_parsed.min()} to {full_parsed.max()} "
                          f"(unparseable: {full_parsed.isna().sum():,})")
        print()

    # 4. Constant or Near-Constant Columns
    const_cols = [c for c in df.columns if df[c].nunique(dropna=True) <= 1]
    if const_cols:
        print(f"--- 4. CONSTANT / EMPTY COLUMNS ---\n  {const_cols}\n")


def audit_cross_file_relationships(dfs: dict[str, pd.DataFrame]) -> None:
    print("=" * 80)
    print("CROSS-FILE COMPARISON & POTENTIAL JOIN KEYS")
    print("=" * 80)
    names = list(dfs.keys())
    col_sets = {name: set(df.columns) for name, df in dfs.items()}

    # Check if all schemas are identical (e.g., train/val/test or time-partitioned)
    unique_schemas = {frozenset(cols) for cols in col_sets.values()}
    if len(unique_schemas) == 1:
        print("All CSV files share the EXACT same column set.")
    else:
        print("CSV files have DIFFERENT schemas. Pairwise column overlap:")
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                n1, n2 = names[i], names[j]
                shared = sorted(col_sets[n1] & col_sets[n2])
                print(f"\n  {n1} <-> {n2}:")
                print(f"    Shared columns ({len(shared)}): {shared}")
                for col in shared:
                    s1 = set(dfs[n1][col].dropna().unique())
                    s2 = set(dfs[n2][col].dropna().unique())
                    overlap = len(s1 & s2)
                    print(f"      - '{col}': {len(s1):,} unique in {n1}, "
                          f"{len(s2):,} unique in {n2}, {overlap:,} overlapping values")
    print()


def main() -> None:
    if not DATASET_DIR.exists():
        print(f"Directory not found: {DATASET_DIR}")
        sys.exit(1)

    csv_files = sorted(DATASET_DIR.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {DATASET_DIR}")
        sys.exit(1)

    with open(REPORT_PATH, "w", encoding="utf-8") as report_file:
        original_stdout = sys.stdout
        sys.stdout = Tee(original_stdout, report_file)
        try:
            print(f"Found {len(csv_files)} CSV file(s) in {DATASET_DIR}\n")
            dfs = {}
            for path in csv_files:
                size_mb = path.stat().st_size / (1024 ** 2)
                df = load_csv_safe(path)
                dfs[path.name] = df
                audit_dataframe(path.name, df, size_mb)

            if len(dfs) > 1:
                audit_cross_file_relationships(dfs)

            print(f"Audit complete. Report saved to: {REPORT_PATH}")
        finally:
            sys.stdout = original_stdout


if __name__ == "__main__":
    main()