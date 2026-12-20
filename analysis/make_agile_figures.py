"""Generate the burn-down chart and the full-series figure, and print correlations."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3,
                     "figure.dpi": 200, "savefig.bbox": "tight"})


def burndown():
    days = ["12-09", "12-10", "12-11", "12-12", "12-13", "12-14", "12-15",
            "12-16", "12-17", "12-18", "12-19", "12-20", "12-21", "12-22"]
    ideal = [52, 48, 44, 40, 36, 32, 28, 24, 20, 16, 12, 8, 4, 0]
    actual = [41, 41, 41, 41, 41, 22, 16, 13, 9, 5, 2, 0, 0, 0]
    x = np.arange(len(days))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(x, ideal, "o-", color="#1f77b4", lw=1.8, label="Estimated (ideal)")
    ax.plot(x, actual, "s--", color="#d62728", lw=1.8, label="Actual")
    ax.set_xticks(x)
    ax.set_xticklabels(days, rotation=45)
    ax.set_ylabel("Remaining effort (hours)")
    ax.set_xlabel("Sprint day (December 2026)")
    ax.set_title("Sprint burn-down chart (total estimate: 56 h)")
    ax.set_ylim(0, 60)
    ax.legend()
    fig.savefig(FIG / "fig5_burndown.png")
    plt.close(fig)


def full_series():
    df = pd.read_csv(ROOT / "data_public" / "public_soil_full.csv", parse_dates=["timestamp"])
    fig, ax = plt.subplots(figsize=(9, 3))
    ax.plot(df["timestamp"], df["soil_moisture_0_to_7cm"], lw=0.9, color="#08519c")
    ax.set_ylabel("Soil moisture (m$^3$/m$^3$)")
    ax.set_xlabel("Time (UTC+8)")
    ax.set_title("Soil moisture, 1 November - 14 December 2026 (30-min series)")
    fig.autofmt_xdate()
    fig.savefig(FIG / "fig6_full_series.png")
    plt.close(fig)


if __name__ == "__main__":
    burndown()
    full_series()
    df = pd.read_csv(ROOT / "data_public" / "public_soil_full.csv")
    cols = ["soil_moisture_0_to_7cm", "soil_temperature_0_to_7cm", "temperature_2m", "relative_humidity_2m"]
    print("correlation (all 44 days):")
    print(df[cols].corr().round(3).to_string())
    d14 = df[df["timestamp"] < "2026-11-18"].copy()
    print("\n48h window correlations:")
    df48 = pd.read_csv(ROOT / "data_public" / "public_soil_48h.csv")
    print(df48[cols].corr().round(3).to_string())
    print("\nmean/std of moisture:", df["soil_moisture_0_to_7cm"].mean().round(3),
          df["soil_moisture_0_to_7cm"].std().round(3))
