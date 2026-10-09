"""VitalDB (SNUADC/PLETH + laboratory glucose). Needs the parquet files from prepare_vitaldb_parquet.py."""
from functools import lru_cache

import pandas as pd
import pyarrow.parquet as pq

from config import VITALDB_CLINICAL_FILE, VITALDB_LAB_FILE, VITALDB_PARQUET_DIR
from matching import get_gluco_valid_db

NAME = "VitalDB"
PPG_TRACK = "SNUADC/PLETH"


@lru_cache(maxsize=1)
def load_glucose():
    lab_data_df = pd.read_csv(VITALDB_LAB_FILE)
    gluc_all = lab_data_df[lab_data_df['name'] == 'gluc']
    gluc_all = gluc_all.sort_values(by=['caseid', 'dt'])
    return gluc_all


def get_caseids():
    return sorted(p.stem for p in VITALDB_PARQUET_DIR.glob("*.parquet"))


def load_df(caseid):
    gluc_all = load_glucose()
    df_cgm = gluc_all[gluc_all["caseid"] == int(caseid)].reset_index(drop=True)
    if len(df_cgm) == 0:
        return None, None

    parquet_file = VITALDB_PARQUET_DIR / f"{caseid}.parquet"
    if PPG_TRACK in pq.read_schema(parquet_file).names:
        df_bvp = pd.read_parquet(parquet_file, columns=["Time", PPG_TRACK])
    else:
        df_bvp = None

    return df_bvp, df_cgm


def preprocess_columns(df_bvp, df_cgm):
    df_bvp["Time"] = pd.to_datetime(df_bvp["Time"]-df_bvp["Time"].iloc[0], unit="s")
    df_bvp = df_bvp.dropna(subset=[PPG_TRACK]).reset_index(drop=True)
    df_bvp = df_bvp.rename(columns={"Time": "datetime"})

    # dt of a lab result is in seconds from the start of the case
    start_time = df_bvp["datetime"].iloc[0]
    df_cgm["datetime"] = start_time + pd.to_timedelta(df_cgm["dt"], unit="s")
    df_cgm = df_cgm.rename(columns={"result": "glucose"})

    return df_bvp, df_cgm


def load_case_subject_map():
    cd_df = pd.read_csv(VITALDB_CLINICAL_FILE)
    cd_df = cd_df[["caseid", "subjectid"]]
    cd_df = cd_df.drop_duplicates()
    return cd_df


def build_valid_df():
    load_glucose()   # read once, shared with the worker processes
    valid_df, counts = get_gluco_valid_db(get_caseids(), load_df, preprocess_columns)

    # A subject can have several cases: use subjectid as sid for subject-wise evaluation
    valid_df["caseid"] = valid_df["sid"].astype(int)
    valid_df = valid_df.merge(load_case_subject_map(), on="caseid")
    valid_df["sid"] = valid_df["subjectid"]
    valid_df = valid_df.drop(columns=["subjectid"])

    return valid_df


def total_counts():
    return {
        "Total_Subjects": load_case_subject_map()["subjectid"].nunique(),
        "Total_Samples": len(load_glucose()),
    }
