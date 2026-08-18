"""Plot Actual vs Predicted kW for a date range from a training output folder.

Edit the constants below and run: python plot_predictions.py
"""
import os
import sys

import pandas as pd
import matplotlib.pyplot as plt

OUTPUT_DIR = "outputs/gpu_quantum_2026-08-12_12-13-48"
START_DATE = "2020-03-22"
DAYS = 7

# None = show the chart instead of saving it.
# "" = save inside OUTPUT_DIR with an auto-generated name.
# Any other string = save to that exact path.
SAVE_PATH = ""

# ---- Post-processing toggles ----
# Clip Predicted_kW <= 0 to 0. Default: off.
ZERO_NEGATIVE_PREDICTIONS = False
# Drop rows where Actual_kW <= 0. Default: on.
FILTER_NEGATIVE_ACTUALS = True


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
        df["Residual_kW"] = df["Actual_kW"] - df["Predicted_kW"]
    if filter_negative_actuals:
        df = df[df["Actual_kW"] > 0]
    return df


def filter_date_range(df, start_date, days):
    start = pd.Timestamp(start_date)
    end = start + pd.Timedelta(days=days)
    mask = (df["Timestamp"] >= start) & (df["Timestamp"] < end)
    return df.loc[mask]


def plot_range(df, start_date, days, run_name, save_path=None):
    fig, ax = plt.subplots(figsize=(16, 6))
    ax.plot(df["Timestamp"], df["Actual_kW"], label="Actual", linewidth=1.5)
    ax.plot(df["Timestamp"], df["Predicted_kW"], label="Predicted", linewidth=1.5)
    ax.set_xlabel("Timestamp")
    ax.set_ylabel("kW")
    ax.set_title(f"Actual vs Predicted kW  |  {start_date} + {days}d  |  {run_name}")
    # ax.grid(True)
    # ax.legend()
    # fig.autofmt_xdate()
    # fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches="tight")
        print(f"Saved chart to {save_path}")
    else:
        plt.show()


def main():
    try:
        df = load_predictions(OUTPUT_DIR)
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    df = apply_postprocessing(df, ZERO_NEGATIVE_PREDICTIONS, FILTER_NEGATIVE_ACTUALS)

    filtered = filter_date_range(df, START_DATE, DAYS)

    if filtered.empty:
        print(
            f"No data in range {START_DATE} + {DAYS}d. "
            f"Available range: {df['Timestamp'].min()} to {df['Timestamp'].max()}"
        )
        sys.exit(1)

    save_path = SAVE_PATH
    if save_path == "":
        save_path = os.path.join(OUTPUT_DIR, f"chart_{START_DATE}_{DAYS}d.png")

    run_name = os.path.basename(os.path.normpath(OUTPUT_DIR))
    plot_range(filtered, START_DATE, DAYS, run_name, save_path)


if __name__ == "__main__":
    main()
