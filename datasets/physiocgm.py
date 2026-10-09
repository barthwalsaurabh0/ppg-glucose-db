"""PhysioCGM (Empatica E4 BVP + Dexcom CGM)."""
import os

import numpy as np
import pandas as pd

from config import PHYSIOCGM_DIR
from matching import get_gluco_valid_db

NAME = "PhysioCGM"
TIMEZONE = "America/Chicago"   # recordings were made at Texas A&M (Central Time with DST)


def get_sids():
    subjects = sorted(PHYSIOCGM_DIR.glob("*_raw"))
    return [subject.name[:-4] for subject in subjects]


def read_empatica_file(file_path, column_names):
    # First row is the start time (unix, UTC), second row the sampling frequency
    with open(file_path, 'r') as f:
        start_time = float(f.readline().split(",")[0].strip())
        fs = float(f.readline().split(",")[0].strip())
    recording_df = pd.read_csv(file_path, names=column_names, skiprows=2)

    n = len(recording_df)
    time_index = pd.to_datetime(start_time + np.arange(n) / fs, unit="s", utc=True)
    time_index = time_index.tz_convert(TIMEZONE)

    recording_df.insert(0, "datetime", time_index)
    return recording_df


def load_cgm(subject):
    cgm_file = os.path.join(PHYSIOCGM_DIR, subject+"_raw", "cgm.csv")
    df_cgm = pd.read_csv(cgm_file, low_memory=False)
    df_cgm = df_cgm.rename(columns={"Timestamp (YYYY-MM-DDThh:mm:ss)": "datetime", "Glucose Value (mg/dL)": "glucose"})
    return df_cgm


def load_df(subject):
    ppg_base_dir = os.path.join(PHYSIOCGM_DIR, subject+"_raw", "e4")

    recordings = os.listdir(ppg_base_dir)
    recordings.sort()

    all_bvp = []

    for recording in recordings:
        bvp_path = os.path.join(ppg_base_dir, recording, "BVP.csv")

        if os.path.exists(bvp_path):
            all_bvp.append(read_empatica_file(bvp_path, column_names=["bvp"]))
        else:
            print("BVP not found for:", recording)

    df_bvp = pd.concat(all_bvp, ignore_index=True)
    df_cgm = load_cgm(subject)

    return df_bvp, df_cgm


def preprocess_columns(df_bvp, df_cgm):
    df_cgm = df_cgm[["datetime", "glucose"]].copy()

    df_cgm["datetime"] = pd.to_datetime(df_cgm["datetime"])
    df_cgm["glucose"] = pd.to_numeric(df_cgm["glucose"], errors="coerce")
    df_cgm = df_cgm.dropna(subset=["datetime", "glucose"])
    df_cgm["glucose"] = df_cgm["glucose"].astype(int)
    df_cgm = df_cgm.reset_index(drop=True)

    # CGM timestamps are local time; drop the ambiguous ones at the DST change
    df_cgm["datetime"] = df_cgm["datetime"].dt.tz_localize(TIMEZONE, ambiguous="NaT")
    df_cgm = df_cgm[df_cgm["datetime"].notna()]

    # Compare BVP and CGM in local time
    df_bvp["datetime"] = df_bvp["datetime"].dt.tz_localize(None)
    df_cgm["datetime"] = df_cgm["datetime"].dt.tz_localize(None)

    return df_bvp, df_cgm


def build_valid_df():
    valid_df, counts = get_gluco_valid_db(get_sids(), load_df, preprocess_columns)
    return valid_df


def count_cgm_samples(subject):
    df_cgm = load_cgm(subject)
    df_cgm = df_cgm[df_cgm["datetime"].notna()]
    return len(df_cgm)


def total_counts():
    sids = get_sids()
    return {
        "Total_Subjects": len(sids),
        "Total_Samples": sum(count_cgm_samples(sid) for sid in sids),
    }
