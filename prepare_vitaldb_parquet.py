"""Convert the SNUADC tracks (500 Hz) of every VitalDB .vital file to parquet for faster loading."""
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import vitaldb
from tqdm import tqdm

from config import N_WORKERS, VITALDB_PARQUET_DIR, VITALDB_VITAL_DIR


def process_vital(recording):
    try:
        if not recording.lower().endswith(".vital"):
            return

        vital_file = vitaldb.VitalFile(os.path.join(VITALDB_VITAL_DIR, recording))

        sensors = vital_file.get_track_names()
        filtered_sensors = [sensor for sensor in sensors if "snuadc" in sensor.lower()]

        if len(filtered_sensors) == 0:
            return

        df = vital_file.to_pandas(
            track_names=filtered_sensors,
            interval=1/500,
            return_timestamp=True
        )

        df.to_parquet(VITALDB_PARQUET_DIR / f"{Path(recording).stem}.parquet")

        return recording

    except Exception as e:
        print(f"Failed {recording}: {e}")


if __name__ == "__main__":
    VITALDB_PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    recordings = os.listdir(VITALDB_VITAL_DIR)

    with ProcessPoolExecutor(max_workers=N_WORKERS) as executor:
        futures = [executor.submit(process_vital, r) for r in recordings]

        for f in tqdm(as_completed(futures), total=len(futures)):
            _ = f.result()
