"""MIMIC-III (matched waveform PLETH + laboratory blood glucose). Needs the file from prepare_mimic3_glucose.py."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from functools import lru_cache

import pandas as pd
import wfdb
from tqdm import tqdm

from config import MIMIC3_GLUCOSE_FILE, MIMIC3_WAVEFORM_DIR, N_WORKERS, TOLERANCE_SEC

NAME = "MIMIC-III"


@lru_cache(maxsize=1)
def load_glucose():
    """All blood glucose lab rows; rows without a numeric value are kept for the total count only."""
    return pd.read_csv(MIMIC3_GLUCOSE_FILE)


@lru_cache(maxsize=1)
def load_glucose_by_subject():
    gluc_df = load_glucose()
    gluc_df = gluc_df[gluc_df["VALUENUM"].notna()]
    return {sid: subject_df for sid, subject_df in gluc_df.groupby("SUBJECT_ID", sort=False)}


def sid_path(sid):
    path = f"p{sid//10000:02}/p{sid:06}"
    return path


def sid_files(sid):
    """Master headers of the waveform records of a subject (records ending with 'n' are numerics)."""
    glob_path = f"{sid_path(sid)}/*.hea"
    files = list(MIMIC3_WAVEFORM_DIR.glob(glob_path))

    files = [f for f in files if f.name.startswith("p") and not f.stem.endswith("n")]

    return files


def sid_ppg_files(sid):
    files = sid_files(sid)
    ppg_files = []

    for file in files:
        try:
            record = wfdb.rdrecord(str(file)[:-4], sampto=1)
        except Exception:
            continue

        signals = record.sig_name
        present = False
        for signal in signals:
            if "pleth" in signal.lower():
                present = True
                break

        if present:
            ppg_files.append(file)

    return ppg_files


def parse_hea_continuous_ranges(file_contents):
    """
    Parses a multi-segment WFDB .hea file's contents and returns a list of tuples
    containing the start and end datetimes of continuous data (excluding gaps '~').
    MIMIC-III is large, so checking the header is much faster than reading the signal.
    """
    lines = file_contents.strip().split('\n')

    lines = [line.split("#")[0].strip() for line in lines]

    if not lines:
        return []

    # 1. Parse master header (Line 1)
    # Format: name/num_segments num_signals sampling_freq num_samples time date
    master_parts = lines[0].strip().split()
    sampling_freq = float(master_parts[2])

    time_str = master_parts[4]
    date_str = master_parts[5]

    # Pad milliseconds if they are missing to ensure strptime works
    if '.' not in time_str:
        time_str += '.000'

    # Base dates are in DD/MM/YYYY format
    start_dt = datetime.strptime(f"{date_str} {time_str}", "%d/%m/%Y %H:%M:%S.%f")

    # 2. Iterate through segments to map out time blocks
    ranges = []
    current_time = start_dt
    block_start = None

    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue

        parts = line.split()
        seg_name = parts[0]
        seg_samples = int(parts[1])

        # Calculate duration of this specific segment
        duration = timedelta(seconds=seg_samples / sampling_freq)

        if seg_name == '~':
            # Gap encountered: close the current continuous block if one is open
            if block_start is not None:
                ranges.append((block_start, current_time))
                block_start = None
        else:
            # Valid data encountered: start a new block if we aren't already in one
            # Segments with 0 samples (layout headers) do not start a block
            if seg_samples > 0 and block_start is None:
                block_start = current_time

        # Advance the running clock by the segment's duration
        current_time += duration

    # 3. Close the final block if the file ended on valid data
    if block_start is not None:
        ranges.append((block_start, current_time))

    return ranges


def check_within(match_time, continuous_periods, tolerance_sec=TOLERANCE_SEC):
    time_delta = timedelta(seconds=tolerance_sec)

    found = False
    for start, end in continuous_periods:
        if match_time >= start-time_delta and match_time <= end+time_delta:
            found = True

    return found


def check_glucose_match(sid):
    ppg_files = sid_ppg_files(sid)
    count = 0
    matched_glucose = []
    matched_time = []

    if ppg_files:
        subject_gluc_df = load_glucose_by_subject()[sid]
        glucose_times = pd.to_datetime(subject_gluc_df["CHARTTIME"])
        glucose_values = subject_gluc_df["VALUENUM"]

        ppg_periods = []
        for ppg_file in ppg_files:
            with open(ppg_file) as fl:
                ppg_periods.append(parse_hea_continuous_ranges(fl.read()))

        for match_time, glucose_value in zip(glucose_times, glucose_values):
            for continuous_periods in ppg_periods:
                if check_within(match_time, continuous_periods):
                    count += 1

                    matched_time.append(match_time)
                    matched_glucose.append(glucose_value)

    return sid, matched_time, matched_glucose, count


def build_valid_df():
    sids = list(load_glucose_by_subject().keys())   # read once, shared with the worker processes

    with ProcessPoolExecutor(max_workers=N_WORKERS) as executor:
        db_full = list(tqdm(executor.map(check_glucose_match, sids, chunksize=16), total=len(sids)))

    rows = []
    for sid, matched_time, matched_glucose, count in db_full:
        for glucose_time, glucose_value in zip(matched_time, matched_glucose):
            rows.append((sid, glucose_time, glucose_value, count))

    valid_df = pd.DataFrame(rows, columns=["sid", "glucose_time", "glucose_value", "count"])

    return valid_df


def total_counts():
    # Total subjects (>40,000) is taken from the MIMIC-III documentation
    return {
        "Total_Subjects": None,
        "Total_Samples": len(load_glucose()),
    }
