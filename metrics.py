"""Constant-predictor (LOSO) metrics and glycemic summary of the usable glucose samples."""
import clarke_error_grid as CEG
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from tqdm import tqdm

from config import HYPERGLYCEMIA_THRESHOLD, HYPOGLYCEMIA_THRESHOLD

METRIC_COLUMNS = ["MAE", "RMSE", "R2", "MARD",
                  "CEG_A", "CEG_B", "CEG_C", "CEG_D", "CEG_E",]

PREDICTORS = {"median": np.median, "mean": np.mean}


def mean_absolute_relative_difference(y_true, y_pred, eps=1e-6):
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    mask = y_true > eps   # avoid divide-by-zero
    y_true = y_true[mask]
    y_pred = y_pred[mask]

    mard = np.mean(np.abs((y_pred - y_true) / y_true)) * 100
    return mard



def clarke_error_grid(actual, predicted):
    zone = CEG.zone(actual, predicted)
    zone_label = {"A": zone[0], "B": zone[1], "C": zone[2], "D": zone[3], "E": zone[4]}
    return zone_label


def metrics_calculation(actuals, predictions):
    mae = mean_absolute_error(actuals, predictions)
    mse = mean_squared_error(actuals, predictions)
    rmse = np.sqrt(mse)
    r2 = r2_score(actuals, predictions)
    mard = mean_absolute_relative_difference(actuals, predictions)
    ceg = clarke_error_grid(actuals, predictions)

    return mae, mse, rmse, r2, mard, ceg


def get_constant_prediction_metrics(valid_df, predictor="median"):
    """Leave-one-subject-out: the median (or mean) glucose of the training subjects is predicted for the held-out subject."""
    rows = []
    constant = PREDICTORS[predictor]

    valid_df = valid_df[["sid", "glucose_value"]]
    sids = valid_df["sid"].unique()

    for sid in tqdm(sids):
        train_set = valid_df[valid_df["sid"] != sid]["glucose_value"].values
        test_set = valid_df[valid_df["sid"] == sid]["glucose_value"].values

        predictions = [constant(train_set)] * len(test_set)

        mae, mse, rmse, r2, mard, ceg = metrics_calculation(test_set, predictions)

        rows.append({
            "Test_Subject_ID": sid,
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2,
            "MARD": mard,
            "CEG_A": ceg["A"],
            "CEG_B": ceg["B"],
            "CEG_C": ceg["C"],
            "CEG_D": ceg["D"],
            "CEG_E": ceg["E"],
        })

    loso_df = pd.DataFrame(rows)
    mean_metrics = loso_df[METRIC_COLUMNS].mean().to_dict()

    return mean_metrics


def zone_glycemic(valid_df):
    hyper_mask = valid_df['glucose_value'] > HYPERGLYCEMIA_THRESHOLD
    hypo_mask = valid_df['glucose_value'] < HYPOGLYCEMIA_THRESHOLD
    eug_mask = ~(hyper_mask | hypo_mask)

    total = len(valid_df)

    perc_eug = round((eug_mask.sum()/total)*100, 2)
    perc_hypo = round((hypo_mask.sum()/total)*100, 2)
    perc_hyper = round((hyper_mask.sum()/total)*100, 2)

    return perc_eug, perc_hypo, perc_hyper


def count_subject_with_all_zones(valid_df):
    count = 0
    sids = valid_df["sid"].unique()

    for sid in sids:
        subject_valid_df = valid_df[valid_df["sid"] == sid]
        perc_eug, perc_hypo, perc_hyper = zone_glycemic(subject_valid_df)

        if perc_eug > 0 and perc_hypo > 0 and perc_hyper > 0:
            count += 1

    return count


def get_glycemic_summary(valid_df):
    perc_eug, perc_hypo, perc_hyper = zone_glycemic(valid_df)
    count = count_subject_with_all_zones(valid_df)

    summary = {
        "Valid_Subjects": len(valid_df["sid"].unique()),
        "Valid_Samples": len(valid_df),
        "Perc_Euglycemia": perc_eug,
        "Perc_Hypoglycemia": perc_hypo,
        "Perc_Hyperglycemia": perc_hyper,
        "Subjects_All_Zones": count,

        "Min_Glucose": valid_df['glucose_value'].min(),
        "Max_Glucose": valid_df['glucose_value'].max(),
        "Mean_Glucose": valid_df['glucose_value'].mean(),
        "Std_Glucose": valid_df['glucose_value'].std(),
    }

    return summary
