"""Paths and constants. Edit the paths below to point to your local copies of the datasets."""
from pathlib import Path

DATA_ROOT = Path("/mnt/project2/DST-SERB/AIIMS-data/Dataset_open")

# BIG IDEAs Lab Glycemic Variability and Wearable Device Data (PhysioNet)
BIGIDEAS_DIR = DATA_ROOT / "physionet_BIGL"

# PhysioCGM (PhysioNet), folders named <subject>_raw
PHYSIOCGM_DIR = DATA_ROOT / "physio_cgm_raw"

# VitalDB
VITALDB_VITAL_DIR = DATA_ROOT / "vitaldb" / "vital_files"
VITALDB_PARQUET_DIR = DATA_ROOT / "vitaldb_parquet"       # written by prepare_vitaldb_parquet.py
VITALDB_LAB_FILE = DATA_ROOT / "vitaldb" / "lab_data.csv"
VITALDB_CLINICAL_FILE = DATA_ROOT / "vitaldb" / "clinical_data.csv"

# MIMIC-III Clinical Database (LABEVENTS) and MIMIC-III Waveform Database Matched Subset
MIMIC3_LABEVENTS_FILE = Path("/mnt/home/csy247562/MIMICIII/LABEVENTS.csv")
MIMIC3_WAVEFORM_DIR = DATA_ROOT / "mimic_3_matched"

# Mendeley PPG-glucose dataset
MENDELEY_LABELS_FILE = DATA_ROOT / "mendeley_dataset" / "Labels" / "Total.csv"

# Outputs
RESULTS_DIR = Path(__file__).resolve().parent / "results"
MIMIC3_GLUCOSE_FILE = RESULTS_DIR / "mimic3_glucose.csv"   # written by prepare_mimic3_glucose.py
TOTALS_FILE = RESULTS_DIR / "dataset_totals.csv"

# A glucose sample is usable if a PPG sample exists within this many seconds of it
TOLERANCE_SEC = 60

# Glycemic zones (mg/dL): hypoglycemia < 70, hyperglycemia > 180
HYPOGLYCEMIA_THRESHOLD = 70
HYPERGLYCEMIA_THRESHOLD = 180

# MIMIC-III blood glucose lab items: 50809 (Blood Gas), 50931 (Chemistry)
MIMIC3_GLUCOSE_ITEMIDS = [50809, 50931]

N_WORKERS = 16
