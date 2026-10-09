"""Extract the blood glucose lab measurements from MIMIC-III LABEVENTS.csv."""
import pandas as pd

from config import MIMIC3_GLUCOSE_FILE, MIMIC3_GLUCOSE_ITEMIDS, MIMIC3_LABEVENTS_FILE

if __name__ == "__main__":
    columns = ["SUBJECT_ID", "ITEMID", "CHARTTIME", "VALUE", "VALUENUM", "VALUEUOM"]
    lab_df = pd.read_csv(MIMIC3_LABEVENTS_FILE, usecols=columns, dtype={"VALUE": str})

    gluc_df = lab_df[lab_df["ITEMID"].isin(MIMIC3_GLUCOSE_ITEMIDS)]

    MIMIC3_GLUCOSE_FILE.parent.mkdir(parents=True, exist_ok=True)
    gluc_df.to_csv(MIMIC3_GLUCOSE_FILE, index=False)

    print("Glucose samples:", len(gluc_df))
    print("With numeric value:", gluc_df["VALUENUM"].notna().sum())
