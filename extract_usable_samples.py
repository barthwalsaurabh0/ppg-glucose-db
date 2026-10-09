"""
Find the usable glucose samples (PPG recorded within +/- 1 minute) of each dataset.

Writes results/valid_df_<dataset>.csv and the total subjects/samples to results/dataset_totals.csv.

    python extract_usable_samples.py --dataset all
"""
import argparse

import pandas as pd

from config import RESULTS_DIR, TOTALS_FILE
from datasets import bigideas, mendeley, mimic3, physiocgm, vitaldb

DATASETS = {
    "bigideas": bigideas,
    "physiocgm": physiocgm,
    "mendeley": mendeley,
    "vitaldb": vitaldb,
    "mimic3": mimic3,
}


def save_totals(name, totals):
    if TOTALS_FILE.exists():
        totals_df = pd.read_csv(TOTALS_FILE, index_col=0)
    else:
        totals_df = pd.DataFrame(columns=["Total_Subjects", "Total_Samples"])

    totals_df.loc[name] = totals
    totals_df.to_csv(TOTALS_FILE, index=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=list(DATASETS) + ["all"], default="all")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    keys = list(DATASETS) if args.dataset == "all" else [args.dataset]

    for key in keys:
        dataset = DATASETS[key]
        print(dataset.NAME)

        valid_df = dataset.build_valid_df()
        valid_df.to_csv(RESULTS_DIR / f"valid_df_{key}.csv", index=False)

        save_totals(dataset.NAME, dataset.total_counts())
        print("Usable glucose samples:", len(valid_df))
