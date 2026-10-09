# Public PPG–glucose datasets: characteristics and constant-predictor baseline

Code for the public dataset analysis in *Machine Learning Methods for Non-Invasive Blood Glucose
Measurement Using Photoplethysmography (PPG): A Systematic Review*:

- **Table 5** – public dataset characteristics and glycemic distributions
- **Table 6** – naive constant (median) predictor under leave-one-subject-out (LOSO) cross-validation

Five datasets are covered: BIG IDEAs Lab, PhysioCGM, VitalDB, MIMIC-III and the Mendeley PPG–glucose dataset.

## Method

**Usable glucose samples.** A glucose sample is usable if a PPG sample was recorded within ±1 minute of it
(`TOLERANCE_SEC` in `config.py`). A usable subject has at least one usable glucose sample. All statistics
in Tables 5 and 6 except the two "Total" rows are computed from the usable samples only.

| Dataset | PPG | Glucose | Notes |
|---|---|---|---|
| BigIdeas | `BVP_<id>.csv` | `Dexcom_<id>.csv` | Non-numeric CGM readings are dropped. |
| PhysioCGM | `e4/*/BVP.csv` | `cgm.csv` | E4 timestamps (UTC) are converted to Central Time, the time zone of the CGM export. Non-numeric CGM readings (`Low`/`High`) are dropped. |
| VitalDB | `SNUADC/PLETH` | `lab_data.csv`, `name == "gluc"` | Matching is per case; subject-wise evaluation uses `subjectid` from `clinical_data.csv`. |
| MIMIC-III | `PLETH` in the matched waveform subset | `LABEVENTS.csv`, ITEMID 50809 and 50931 (blood glucose) | Signal availability is read from the multi-segment record headers, without loading the waveforms. A glucose sample is counted once for every waveform record that covers it. |
| Mendeley | – | `Labels/Total.csv` | Every PPG recording has one glucose label, so all samples are usable. |

**Glycemic zones.** Hypoglycemia < 70 mg/dL, hyperglycemia > 180 mg/dL, euglycemia otherwise.

**Constant predictor.** For every held-out subject, the median glucose of all other subjects is predicted
for each of its samples. MAE, RMSE, R², MARD and Clarke Error Grid (CEG) zone percentages are computed per
held-out subject and averaged over subjects. `NCEG_*` are CEG percentages in which hypo-, eu- and
hyperglycemic reference samples each carry one third of the weight; they are defined only for subjects
with samples in all three zones.

## Usage

```bash
pip install -r requirements.txt
```

Set the dataset paths in `config.py`, then:

```bash
# One-time preparation
python prepare_vitaldb_parquet.py     # .vital -> parquet (SNUADC tracks, 500 Hz)
python prepare_mimic3_glucose.py      # blood glucose rows of LABEVENTS.csv

# Usable glucose samples of each dataset -> results/valid_df_<dataset>.csv
python extract_usable_samples.py --dataset all    # or bigideas | physiocgm | mendeley | vitaldb | mimic3

# Tables 5 and 6 -> results/metrics_glycemic_summary.csv, results/metrics_constant_prediction_summary.csv
python compute_summary.py
python compute_summary.py --predictor mean        # mean instead of median predictor
```

## Files

| File | Purpose |
|---|---|
| `config.py` | Dataset paths, tolerance, glycemic thresholds |
| `matching.py` | Matching of glucose samples with PPG within the tolerance |
| `metrics.py` | LOSO constant-predictor metrics and glycemic summary |
| `datasets/` | Loading and preprocessing of each dataset |
| `prepare_*.py` | One-time conversion of VitalDB and MIMIC-III source files |
| `extract_usable_samples.py` | Writes the usable glucose samples and total counts |
| `compute_summary.py` | Writes the summary tables |

## Output columns

`metrics_glycemic_summary.csv` (Table 5): `Total_Subjects`, `Total_Samples`, `Valid_Subjects`,
`Valid_Samples`, `Perc_Euglycemia`, `Perc_Hypoglycemia`, `Perc_Hyperglycemia`, `Subjects_All_Zones`,
`Min_Glucose`, `Max_Glucose`, `Mean_Glucose`, `Std_Glucose`.

`metrics_constant_prediction_summary.csv` (Table 6): `MAE`, `RMSE`, `R2`, `MARD`, `CEG_A`–`CEG_E`,
`NCEG_A`–`NCEG_E`.

The total number of MIMIC-III subjects is taken from the MIMIC-III documentation and is left empty.
R² is undefined for held-out subjects with a single glucose sample; these are skipped in the R² mean.
