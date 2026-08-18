"""Classify each day covered by a predictions.csv as Sunny / Partly Cloudy /
Cloudy, using the daily clear-sky index (measured Irradiance vs. the
clear-sky reference R0 from the raw data), and write the result alongside
the original predictions as predictions_enhanced.csv in the same folder.

Edit the constants below and run: python classify_sky_condition.py
"""
import os
import sys

import numpy as np
import pandas as pd

# Any run's output folder -- a top-level gpu_quantum_* run or a
# re_run_model*/test-data_re_run_model* subfolder, as long as it has a
# predictions.csv. Change this per run; nothing else needs editing.
OUTPUT_DIR = "outputs/gpu_quantum_2026-08-12_12-13-48/re_run_model2026-08-13_14-05-17"

# Raw data to pull Irradiance/R0/cloud_cover_nwp from for the join. If
# OUTPUT_DIR is a "test-data_"-prefixed rerun (see gpu_predictions2-rerun.py),
# predictions.csv was evaluated on FIU_test.csv instead of FIU_train.csv, so
# that's what needs to be joined against -- resolve_raw_data_csv() below
# switches automatically; this constant is just the default/fallback.
RAW_DATA_CSV = "FIU_train.csv"

# Daily clear-sky index threshold (mean Irradiance / R0 over daylight hours,
# i.e. samples where R0 > 0).
#   Kt >= SUNNY_THRESHOLD -> "Sunny"
#   Kt <  SUNNY_THRESHOLD -> "Cloudy"
SUNNY_THRESHOLD = 0.75


def load_predictions(output_dir):
    csv_path = os.path.join(output_dir, "predictions.csv")
    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"No predictions.csv found in {output_dir}")
    df = pd.read_csv(csv_path)
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    return df


def resolve_raw_data_csv(output_dir):
    folder_name = os.path.basename(os.path.normpath(output_dir))
    if folder_name.startswith("test-data_") and os.path.isfile("FIU_test.csv"):
        return "FIU_test.csv"
    return RAW_DATA_CSV


def load_weather_features(raw_csv_path):
    if not os.path.isfile(raw_csv_path):
        raise FileNotFoundError(f"Raw data CSV not found: {raw_csv_path}")
    raw = pd.read_csv(raw_csv_path)
    # Raw timestamps carry a local UTC offset; predictions.csv timestamps were
    # written from tz-aware UTC values with the offset stripped, so both sides
    # must be normalized to naive UTC before joining (see ui/error_analysis.py).
    raw["Timestamp"] = pd.to_datetime(raw["Timestamp"], utc=True).dt.tz_localize(None)
    return raw[["Timestamp", "Irradiance", "R0", "cloud_cover_nwp"]]


def classify_sky_condition(kt):
    if pd.isna(kt):
        return "Unknown"
    if kt >= SUNNY_THRESHOLD:
        return "Sunny"
    return "Cloudy"


def build_enhanced(df, weather):
    merged = df.merge(weather, on="Timestamp", how="left")
    if merged["R0"].notna().sum() == 0:
        raise ValueError(
            "No overlapping timestamps between predictions.csv and the raw data CSV. "
            "Check that RAW_DATA_CSV (or its test-data auto-selection) points at the "
            "same dataset the predictions were evaluated on."
        )

    merged["Date"] = merged["Timestamp"].dt.date
    merged["ClearnessIndex"] = np.where(merged["R0"] > 0, merged["Irradiance"] / merged["R0"], np.nan)

    daylight = merged[merged["R0"] > 0]
    daily = daylight.groupby("Date").agg(
        IrradianceSum=("Irradiance", "sum"),
        R0Sum=("R0", "sum"),
        DailyAvgCloudCoverPct=("cloud_cover_nwp", "mean"),
        DaylightSamples=("Irradiance", "count"),
    )
    # Daily clearness index = ratio of daily *sums*, not the mean of
    # per-sample ratios. Near sunrise/sunset R0 is tiny, so a per-sample
    # ratio blows up on any small irradiance noise there (mean-of-ratios was
    # tried and produced Kt up to 22, uncorrelated with actual cloud cover);
    # summing first lets those near-zero-denominator samples wash out instead
    # of dominating the average (standard definition: Kt = daily H / daily H0).
    daily["DailyClearnessIndex"] = daily["IrradianceSum"] / daily["R0Sum"]
    daily["SkyCondition"] = daily["DailyClearnessIndex"].apply(classify_sky_condition)
    daily = daily.drop(columns=["IrradianceSum", "R0Sum"])

    enhanced = merged.merge(
        daily[["DailyClearnessIndex", "DailyAvgCloudCoverPct", "SkyCondition"]],
        on="Date",
        how="left",
    )
    enhanced["SkyCondition"] = enhanced["SkyCondition"].fillna("Unknown")

    output_cols = list(df.columns) + [
        "Irradiance",
        "R0",
        "cloud_cover_nwp",
        "ClearnessIndex",
        "DailyClearnessIndex",
        "DailyAvgCloudCoverPct",
        "SkyCondition",
    ]
    return enhanced[output_cols], daily


def main():
    try:
        df = load_predictions(OUTPUT_DIR)
        raw_csv_path = resolve_raw_data_csv(OUTPUT_DIR)
        weather = load_weather_features(raw_csv_path)
        enhanced, daily = build_enhanced(df, weather)
    except (FileNotFoundError, ValueError) as e:
        print(e)
        sys.exit(1)

    print(f"Joined against: {raw_csv_path}")
    print("\n=== Daily sky condition ===")
    print(daily.to_string(float_format=lambda x: f"{x:.3f}"))

    print("\n=== Day count by condition ===")
    print(daily["SkyCondition"].value_counts())

    out_path = os.path.join(OUTPUT_DIR, "predictions_enhanced.csv")
    enhanced.to_csv(out_path, index=False)
    print(f"\nSaved enhanced predictions to: {out_path}")


if __name__ == "__main__":
    main()
