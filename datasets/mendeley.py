"""Mendeley PPG-glucose dataset: every PPG recording has one glucose label."""
import pandas as pd

from config import MENDELEY_LABELS_FILE

NAME = "Mendeley"


def build_valid_df():
    labels_df = pd.read_csv(MENDELEY_LABELS_FILE)
    valid_df = labels_df.rename(columns={"ID": "sid", "Glucose": "glucose_value"})[["sid", "glucose_value"]]
    return valid_df


def total_counts():
    labels_df = pd.read_csv(MENDELEY_LABELS_FILE)
    return {
        "Total_Subjects": labels_df["ID"].nunique(),
        "Total_Samples": len(labels_df),
    }
