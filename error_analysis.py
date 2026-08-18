"""Error analysis: residuals by hour-of-day, and by cloud cover / irradiance.

Edit the constants below and run: python error_analysis.py
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

OUTPUT_DIR = "outputs/gpu_quantum_2026-08-12_12-13-48/re_run_model2026-08-13_14-05-17"
RAW_DATA_CSV = "FIU_train.csv"  # only needed for the cloud cover / irradiance analysis

# ---- Post-processing toggles (mirrors ui/plot_predictions.py) ----
# Clip Predicted_kW <= 0 to 0. Default: off.
ZERO_NEGATIVE_PREDICTIONS = False
# Drop rows where Actual_kW <= 0. Default: on.
FILTER_NEGATIVE_ACTUALS = True

# Cloud cover bin edges, in percent.
CLOUD_COVER_BINS = [0, 20, 40, 60, 80, 100]
# Number of equal-sized (quantile) irradiance bins.
IRRADIANCE_QUANTILE_BINS = 5

# None = show the chart instead of saving it.
# "" = save inside OUTPUT_DIR with an auto-generated name.
# Any other string = save to that exact path.
SAVE_PATH_HOUR = None
SAVE_PATH_WEATHER = None


def load_predictions(output_dir):
    csv_path = os.path.join(output_dir, "predictions.csv")
    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"No predictions.csv found in {output_dir}")
    df = pd.read_csv(csv_path)
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    return df


def apply_postprocessing(df, zero_negative_predictions, filter_negative_actuals):
    df = df.copy()
    if zero_negative_predictions:
        df["Predicted_kW"] = df["Predicted_kW"].clip(lower=0)
    if filter_negative_actuals:
        df = df[df["Actual_kW"] > 0]
    df["Residual_kW"] = df["Actual_kW"] - df["Predicted_kW"]
    return df


def resolve_save_path(save_path, output_dir, default_name):
    if save_path == "":
        return os.path.join(output_dir, default_name)
    return save_path


def finish_figure(fig, save_path):
    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches="tight")
        print(f"Saved chart to {save_path}")
    else:
        plt.show()


def error_stats(residuals):
    return pd.Series({
        "MAE": residuals.abs().mean(),
        "RMSE": np.sqrt((residuals ** 2).mean()),
        "Bias": residuals.mean(),
        "Count": residuals.count(),
    })


# ---------------------------------------------------------------
# Analysis 1: Error by time-of-day
# ---------------------------------------------------------------

def plot_error_by_hour(df, run_name, save_path=None):
    df = df.copy()
    df["Hour"] = df["Timestamp"].dt.hour

    hourly = df.groupby("Hour")["Residual_kW"].apply(error_stats).unstack().reindex(range(24))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 9), sharex=True)

    box_data = [df.loc[df["Hour"] == h, "Residual_kW"].values for h in range(24)]
    ax1.boxplot(box_data, positions=range(24), showfliers=False)
    ax1.axhline(0, color="red", linestyle="--", linewidth=1)
    ax1.set_ylabel("Residual (Actual - Predicted) kW")
    ax1.set_title(f"Error by Time-of-Day  |  {run_name}")
    ax1.grid(True, axis="y")

    x = np.arange(24)
    ax2.bar(x - 0.2, hourly["MAE"], width=0.4, label="MAE")
    ax2.bar(x + 0.2, hourly["RMSE"], width=0.4, label="RMSE")
    ax2.set_xlabel("Hour of Day")
    ax2.set_ylabel("Error (kW)")
    ax2.set_xticks(x)
    ax2.legend()
    ax2.grid(True, axis="y")

    fig.tight_layout()
    finish_figure(fig, save_path)
    return hourly


# ---------------------------------------------------------------
# Analysis 2: Error vs cloud cover / irradiance
# ---------------------------------------------------------------

def load_weather_features(raw_csv_path):
    if not os.path.isfile(raw_csv_path):
        raise FileNotFoundError(f"Raw data CSV not found: {raw_csv_path}")
    raw = pd.read_csv(raw_csv_path)
    # Raw timestamps carry a local UTC offset; predictions.csv timestamps were
    # written from tz-aware UTC values with the offset stripped, so both sides
    # must be normalized to naive UTC before joining.
    raw["Timestamp"] = pd.to_datetime(raw["Timestamp"], utc=True).dt.tz_localize(None)
    return raw[["Timestamp", "Irradiance", "cloud_cover_nwp"]]


def plot_error_by_weather(df, raw_csv_path, run_name, save_path=None):
    weather = load_weather_features(raw_csv_path)
    merged = df.merge(weather, on="Timestamp", how="inner")
    if merged.empty:
        raise ValueError(
            "No overlapping timestamps between predictions and raw data. "
            "Check RAW_DATA_CSV points at the same dataset the model was trained on."
        )

    merged["CloudCoverBin"] = pd.cut(merged["cloud_cover_nwp"], bins=CLOUD_COVER_BINS, include_lowest=True)
    merged["IrradianceBin"] = pd.qcut(merged["Irradiance"], q=IRRADIANCE_QUANTILE_BINS, duplicates="drop")

    cloud_stats = merged.groupby("CloudCoverBin", observed=True)["Residual_kW"].apply(error_stats).unstack()
    irr_stats = merged.groupby("IrradianceBin", observed=True)["Residual_kW"].apply(error_stats).unstack()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    x1 = np.arange(len(cloud_stats))
    ax1.bar(x1 - 0.2, cloud_stats["MAE"], width=0.4, label="MAE")
    ax1.bar(x1 + 0.2, cloud_stats["RMSE"], width=0.4, label="RMSE")
    ax1.set_xticks(x1)
    ax1.set_xticklabels([str(i) for i in cloud_stats.index], rotation=45, ha="right")
    ax1.set_xlabel("Cloud Cover (%)")
    ax1.set_ylabel("Error (kW)")
    ax1.set_title("Error vs Cloud Cover")
    ax1.legend()
    ax1.grid(True, axis="y")

    x2 = np.arange(len(irr_stats))
    ax2.bar(x2 - 0.2, irr_stats["MAE"], width=0.4, label="MAE")
    ax2.bar(x2 + 0.2, irr_stats["RMSE"], width=0.4, label="RMSE")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([str(i) for i in irr_stats.index], rotation=45, ha="right")
    ax2.set_xlabel("Irradiance (W/m^2), quantile bins")
    ax2.set_ylabel("Error (kW)")
    ax2.set_title("Error vs Irradiance")
    ax2.legend()
    ax2.grid(True, axis="y")

    fig.suptitle(f"Error vs Weather Conditions  |  {run_name}")
    fig.tight_layout()
    finish_figure(fig, save_path)
    return cloud_stats, irr_stats


def main():
    try:
        df = load_predictions(OUTPUT_DIR)
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    df = apply_postprocessing(df, ZERO_NEGATIVE_PREDICTIONS, FILTER_NEGATIVE_ACTUALS)
    run_name = os.path.basename(os.path.normpath(OUTPUT_DIR))

    hour_save = resolve_save_path(SAVE_PATH_HOUR, OUTPUT_DIR, "error_by_hour.png")
    hourly_stats = plot_error_by_hour(df, run_name, hour_save)
    print("\n=== Error by Hour ===")
    print(hourly_stats)

    try:
        weather_save = resolve_save_path(SAVE_PATH_WEATHER, OUTPUT_DIR, "error_by_weather.png")
        cloud_stats, irr_stats = plot_error_by_weather(df, RAW_DATA_CSV, run_name, weather_save)
        print("\n=== Error by Cloud Cover ===")
        print(cloud_stats)
        print("\n=== Error by Irradiance Bin ===")
        print(irr_stats)
    except (FileNotFoundError, ValueError) as e:
        print(e)
        sys.exit(1)


if __name__ == "__main__":
    main()
