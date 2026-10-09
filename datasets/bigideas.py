"""BIG IDEAs Lab Glycemic Variability and Wearable Device Data (Empatica E4 BVP + Dexcom CGM)."""
import os

import pandas as pd

from config import BIGIDEAS_DIR
from matching import get_gluco_valid_db

NAME = "BigIdeas"
SIDS = [f"{i:03d}" for i in range(1, 17)]


def load_cgm(subject):
    cgm_file = os.path.join(BIGIDEAS_DIR, subject, f"Dexcom_{subject}.csv")
    df_cgm = pd.read_csv(cgm_file)
    df_cgm = df_cgm.rename(columns={"Timestamp (YYYY-MM-DDThh:mm:ss)": "datetime", "Glucose Value (mg/dL)": "glucose"})
    return df_cgm


def load_df(subject):
    bvp_file = os.path.join(BIGIDEAS_DIR, subject, f"BVP_{subject}.csv")

    df_bvp = pd.read_csv(bvp_file, usecols=["datetime"])
    df_cgm = load_cgm(subject)

    return df_bvp, df_cgm


def preprocess_columns(df_bvp, df_cgm):
    # First 12 rows of the Dexcom export are device/alert settings
    df_cgm = df_cgm.iloc[12:]
    df_cgm = df_cgm[["datetime", "glucose"]]
    df_cgm = df_cgm.reset_index(drop=True)

    df_bvp["datetime"] = pd.to_datetime(df_bvp["datetime"])
    df_cgm["datetime"] = pd.to_datetime(df_cgm["datetime"])

    df_cgm["glucose"] = pd.to_numeric(df_cgm["glucose"], errors="coerce")
    df_cgm = df_cgm.dropna(subset=["glucose"])
    df_cgm["glucose"] = df_cgm["glucose"].astype(int)

    return df_bvp, df_cgm


def build_valid_df():
    valid_df, counts = get_gluco_valid_db(SIDS, load_df, preprocess_columns)
    return valid_df


def count_cgm_samples(subject):
    df_cgm = load_cgm(subject)
    df_cgm = df_cgm[["datetime", "glucose"]].copy()

    df_cgm["datetime"] = pd.to_datetime(df_cgm["datetime"])
    df_cgm["glucose"] = pd.to_numeric(df_cgm["glucose"], errors="coerce")
    df_cgm = df_cgm.dropna()

    return len(df_cgm)


def total_counts():
    return {
        "Total_Subjects": len(SIDS),
        "Total_Samples": sum(count_cgm_samples(sid) for sid in SIDS),
    }
