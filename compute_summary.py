"""
Dataset characteristics and constant-predictor baseline from the usable glucose samples.

Writes results/metrics_glycemic_summary.csv and results/metrics_constant_prediction_summary.csv.

    python compute_summary.py                    # median predictor
    python compute_summary.py --predictor mean
"""
import argparse
import warnings

import pandas as pd
from sklearn.exceptions import UndefinedMetricWarning

from config import RESULTS_DIR, TOTALS_FILE
from extract_usable_samples import DATASETS
from metrics import PREDICTORS, get_constant_prediction_metrics, get_glycemic_summary

# R2 is not defined for held-out subjects with a single glucose sample (NaN, skipped in the mean)
warnings.filterwarnings("ignore", category=UndefinedMetricWarning)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictor", choices=list(PREDICTORS), default="median")
    args = parser.parse_args()

    metrics_gsum = {}
    metrics_cpred = {}

    for key, dataset in DATASETS.items():
        valid_file = RESULTS_DIR / f"valid_df_{key}.csv"
        if not valid_file.exists():
            print(f"{valid_file.name} not found, skipping {dataset.NAME}")
            continue

        valid_df = pd.read_csv(valid_file)

        metrics_gsum[dataset.NAME] = get_glycemic_summary(valid_df)
        metrics_cpred[dataset.NAME] = get_constant_prediction_metrics(valid_df, predictor=args.predictor)

    final_df_gsum = pd.DataFrame.from_dict(metrics_gsum, orient="index")
    final_df_cpred = pd.DataFrame.from_dict(metrics_cpred, orient="index")

    if TOTALS_FILE.exists():
        totals_df = pd.read_csv(TOTALS_FILE, index_col=0).astype("Int64")
        final_df_gsum = totals_df.join(final_df_gsum, how="right")

    suffix = "" if args.predictor == "median" else f"_{args.predictor}"
    final_df_gsum.to_csv(RESULTS_DIR / "metrics_glycemic_summary.csv", index=True)
    final_df_cpred.to_csv(RESULTS_DIR / f"metrics_constant_prediction_summary{suffix}.csv", index=True)

    print(final_df_gsum.T)
    print(final_df_cpred.T)
