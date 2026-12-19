"""
MIMIC-III "last glucose + elapsed time" experiment (Discussion, S20 comparison).

Predicts each blood-glucose lab value from two features only:
  1. the previous glucose value of the same subject
  2. the time (seconds) since that previous measurement

Steps:
  - Load blood glucose lab values (written by prepare_mimic3_glucose.py).
  - Keep 70 < glucose < 250 mg/dL (the same label range as S20). No other value filter.
  - Build features per subject in time order. The first measurement of each
    subject has no history and gets the placeholder -1000 for both features.
  - Subject-wise split: 90% of subjects train, 10% test (seed 42), so no
    subject appears in both sets.
  - Random forest (max_depth=10, otherwise scikit-learn defaults).
  - Report MAE, RMSE, R2, MARD and Clarke Error Grid zones on the test set,
    together with two reference predictors (training median; carry the last value forward).

Usage:
    python mimic3_last_glucose_rf.py [path/to/mimic3_glucose.csv]
"""
import sys

import numpy as np
import pandas as pd
import clarke_error_grid as ceg
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from config import MIMIC3_GLUCOSE_FILE

SEED = 42
GLUCOSE_CSV = sys.argv[1] if len(sys.argv) > 1 else MIMIC3_GLUCOSE_FILE
MISSING = -1000.0


def load_features(path):
    df = pd.read_csv(path, usecols=["SUBJECT_ID", "CHARTTIME", "VALUENUM"])
    df.columns = ["sid", "time", "glucose"]
    df["time"] = pd.to_datetime(df["time"], format="ISO8601")
    df = df.dropna(subset=["glucose"])
    df = df[(df["glucose"] > 70) & (df["glucose"] < 250)]
    df = df.sort_values(["sid", "time"]).reset_index(drop=True)

    g = df.groupby("sid")
    df["dt_s"] = g["time"].diff().dt.total_seconds()
    df["prev_glucose"] = g["glucose"].shift(1)
    return df.fillna({"dt_s": MISSING, "prev_glucose": MISSING})


def metrics(y, p):
    # zone counts -> percentages (the package's percentage mode rounds each zone first)
    zones = [100 * c / len(y) for c in ceg.zone(list(y), list(p), percentage=False)]
    return {
        "n": len(y),
        "MAE": mean_absolute_error(y, p),
        "RMSE": np.sqrt(mean_squared_error(y, p)),
        "R2": r2_score(y, p),
        "MARD%": np.mean(np.abs(p - y) / y) * 100,
        **{f"CEG_{z}%": v for z, v in zip("ABCDE", zones)},
    }


def main():
    df = load_features(GLUCOSE_CSV)

    sids = df["sid"].unique()
    rng = np.random.default_rng(SEED)
    test_sids = set(rng.permutation(sids)[int(0.9 * len(sids)):])
    test = df["sid"].isin(test_sids)

    X = df[["dt_s", "prev_glucose"]].to_numpy(float)
    y = df["glucose"].to_numpy(float)
    X_tr, y_tr, X_te, y_te = X[~test], y[~test], X[test], y[test]

    print(f"Samples: {len(df):,}  Subjects: {len(sids):,}  "
          f"(train {len(sids) - len(test_sids):,} / test {len(test_sids):,})")

    rf = RandomForestRegressor(max_depth=10, n_jobs=-1)
    rf.fit(X_tr, y_tr)

    median = np.median(y_tr)
    carry = np.where(X_te[:, 1] == MISSING, median, X_te[:, 1])

    rows = {
        "Random forest (last glucose + elapsed time)": metrics(y_te, rf.predict(X_te)),
        "Constant training median": metrics(y_te, np.full_like(y_te, median)),
        "Carry last value forward": metrics(y_te, carry),
    }
    pd.set_option("display.width", 200)
    out = pd.DataFrame(rows).T
    out["CEG_A+B%"] = out["CEG_A%"] + out["CEG_B%"]
    print(out.round(3).to_string())


if __name__ == "__main__":
    main()
