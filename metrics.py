"""Constant-predictor (LOSO) metrics and glycemic summary of the usable glucose samples."""
import clarke_error_grid as CEG
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from tqdm import tqdm

from config import HYPERGLYCEMIA_THRESHOLD, HYPOGLYCEMIA_THRESHOLD

METRIC_COLUMNS = ["MAE", "RMSE", "R2", "MARD",
                  "CEG_A", "CEG_B", "CEG_C", "CEG_D", "CEG_E",
                  "NCEG_A", "NCEG_B", "NCEG_C", "NCEG_D", "NCEG_E"]

PREDICTORS = {"median": np.median, "mean": np.mean}


def mean_absolute_relative_difference(y_true, y_pred, eps=1e-6):
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    mask = y_true > eps   # avoid divide-by-zero
    y_true = y_true[mask]
    y_pred = y_pred[mask]

    mard = np.mean(np.abs((y_pred - y_true) / y_true)) * 100
    return mard


def zone_normalized(ref_values, pred_values, hyperglycemia_threshold=HYPERGLYCEMIA_THRESHOLD, hypoglycemia_threshold=HYPOGLYCEMIA_THRESHOLD, percentage=True, throw_error=True):
    """Clarke Error Grid where hypo-, eu- and hyperglycemic reference samples each carry one third of the weight."""
    hypo_count = 0
    eugly_count = 0
    hyper_count = 0

    zone = [0] * 5

    for i in range(len(ref_values)):
        if ref_values[i] < hypoglycemia_threshold:
            hypo_count += 1
        elif ref_values[i] > hyperglycemia_threshold:
            hyper_count += 1
        else:
            eugly_count += 1

    if hypo_count == 0 or hyper_count == 0 or eugly_count == 0:
        if throw_error:
            raise Exception("Each region should at least have one value")
        else:
            zone = [None] * 5
            return zone

    for i in range(len(ref_values)):

        if ref_values[i] < hypoglycemia_threshold:
            weight = 1/(3*hypo_count)
        elif ref_values[i] > hyperglycemia_threshold:
            weight = 1/(3*hyper_count)
        else:
            weight = 1/(3*eugly_count)

        if (ref_values[i] <= 70 and pred_values[i] <= 70) or (pred_values[i] <= 1.2*ref_values[i] and pred_values[i] >= 0.8*ref_values[i]):
            zone[0] += weight    # Zone A

        elif (ref_values[i] >= 180 and pred_values[i] <= 70) or (ref_values[i] <= 70 and pred_values[i] >= 180):
            zone[4] += weight    # Zone E

        elif ((ref_values[i] >= 70 and ref_values[i] <= 290) and pred_values[i] >= ref_values[i] + 110) or ((ref_values[i] >= 130 and ref_values[i] <= 180) and (pred_values[i] <= (7/5)*ref_values[i] - 182)):
            zone[2] += weight    # Zone C

        elif (ref_values[i] >= 240 and (pred_values[i] >= 70 and pred_values[i] <= 180)) or (ref_values[i] <= 175/3 and pred_values[i] <= 180 and pred_values[i] >= 70) or ((ref_values[i] >= 175/3 and ref_values[i] <= 70) and pred_values[i] >= (6/5)*ref_values[i]):
            zone[3] += weight    # Zone D

        else:
            zone[1] += weight    # Zone B

    if percentage:
        for i in range(len(zone)):
            zone[i] = round(zone[i] * 100, 2)

    return zone


def clarke_error_grid(actual, predicted, normalize=False):
    if normalize:
        zone = zone_normalized(actual, predicted, throw_error=False)
    else:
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
    nceg = clarke_error_grid(actuals, predictions, normalize=True)

    return mae, mse, rmse, r2, mard, ceg, nceg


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

        mae, mse, rmse, r2, mard, ceg, nceg = metrics_calculation(test_set, predictions)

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
            "NCEG_A": nceg["A"],
            "NCEG_B": nceg["B"],
            "NCEG_C": nceg["C"],
            "NCEG_D": nceg["D"],
            "NCEG_E": nceg["E"],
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
