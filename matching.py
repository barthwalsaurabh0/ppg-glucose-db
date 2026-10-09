"""Matching of glucose samples with a PPG signal recorded within +/- TOLERANCE_SEC."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from tqdm import tqdm

from config import N_WORKERS, TOLERANCE_SEC


def find_matching_glucose(sid, df_bvp, df_cgm):
    search_array = df_bvp["datetime"].values
    cgm_array = df_cgm["datetime"].values
    glucose_array = df_cgm["glucose"].values
    valid_db = []

    tol = np.timedelta64(TOLERANCE_SEC, 's')

    count = 0

    for i, cgm_time in enumerate(cgm_array):
        cgm_value = glucose_array[i]

        # Find insertion index
        idx = np.searchsorted(search_array, cgm_time)

        for j in [idx-1, idx]:
            if 0 <= j < len(search_array):
                if abs(search_array[j] - cgm_time) <= tol:
                    count += 1
                    valid_db.append((sid, j, cgm_time, cgm_value))
                    break

    return count, valid_db


def get_subject_valid_values(args):
    sid, load_df, preprocess_columns = args

    df_bvp, df_cgm = load_df(sid)

    if df_bvp is None or df_cgm is None:
        return None, None, None

    df_bvp, df_cgm = preprocess_columns(df_bvp, df_cgm)

    # If not sorted, sort them
    if not df_cgm["datetime"].is_monotonic_increasing:
        df_cgm = df_cgm.sort_values(by="datetime").reset_index(drop=True)

    if not df_bvp["datetime"].is_monotonic_increasing:
        df_bvp = df_bvp.sort_values(by="datetime").reset_index(drop=True)

    count, subject_valid_db = find_matching_glucose(sid, df_bvp, df_cgm)

    return count, subject_valid_db, sid


def get_gluco_valid_db(sids, load_df, preprocess_columns, parallel=True):
    counts = {}
    valid_db = []

    tasks = [(sid, load_df, preprocess_columns) for sid in sids]

    if parallel:
        with ProcessPoolExecutor(max_workers=N_WORKERS) as executor:
            results = list(tqdm(executor.map(get_subject_valid_values, tasks), total=len(tasks)))
    else:
        results = [get_subject_valid_values(task) for task in tqdm(tasks)]

    for count, subject_valid_db, sid in results:
        if sid is None:
            continue

        valid_db.extend(subject_valid_db)
        counts[sid] = count

    valid_df = pd.DataFrame(valid_db, columns=["sid", "bvp_index", "glucose_time", "glucose_value"])

    return valid_df, counts
