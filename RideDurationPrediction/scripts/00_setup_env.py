import subprocess
import sys

PACKAGES = [
    "numpy",
    "pandas",
    "pyarrow",
    "scikit-learn",
    "xgboost",
    "lightgbm",
    "catboost",
]

def install_packages():
    print("Installing / verifying packages in current environment...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", *PACKAGES])

def test_gpu():
    import numpy as np
    X = np.random.randn(1000, 10).astype(np.float32)
    y = np.random.randn(1000).astype(np.float32)

    print("\n--- Testing XGBoost CUDA ---")
    try:
        import xgboost as xgb
        model = xgb.XGBRegressor(n_estimators=5, tree_method="hist", device="cuda")
        model.fit(X, y)
        print(f"XGBoost {xgb.__version__}: GPU (CUDA) OK")
    except Exception as e:
        print(f"XGBoost GPU failed: {e}")

    print("\n--- Testing CatBoost CUDA ---")
    try:
        from catboost import CatBoostRegressor
        cb = CatBoostRegressor(iterations=5, task_type="GPU", verbose=0)
        cb.fit(X, y)
        print("CatBoost: GPU (CUDA) OK")
    except Exception as e:
        print(f"CatBoost GPU failed: {e}")

    print("\n--- Testing LightGBM ---")
    import lightgbm as lgb
    print(f"LightGBM {lgb.__version__}: Installed (will use multi-core CPU)")

if __name__ == "__main__":
    install_packages()
    test_gpu()