"""Draw the report figures from the analysis outputs."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3,
                     "figure.dpi": 200, "savefig.bbox": "tight"})


def fig_timeseries_48h():
    df = pd.read_csv(ROOT / "data_public" / "public_soil_48h.csv", parse_dates=["timestamp"])
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    ax1.plot(df["timestamp"], df["soil_moisture_0_to_7cm"], color="#1f77b4", lw=1.4)
    ax1.set_ylabel("Soil moisture (m$^3$/m$^3$)")
    ax1.set_title("48-hour rain-free window (public dataset, 30-min sampling)")
    ax2.plot(df["timestamp"], df["soil_temperature_0_to_7cm"], color="#d62728", lw=1.4,
             label="soil temperature")
    ax2.plot(df["timestamp"], df["temperature_2m"], color="#2ca02c", lw=1.2,
             ls="--", label="air temperature")
    ax2.set_ylabel("Temperature (°C)")
    ax2.set_xlabel("Time (UTC+8)")
    ax2.legend(loc="upper right", fontsize=8)
    fig.autofmt_xdate()
    fig.savefig(OUT / "fig1_series_48h.png")
    plt.close(fig)


def fig_denoise():
    s = pd.read_csv(ROOT / "analysis" / "series.csv", parse_dates=["timestamp"])
    zoom = s.iloc[:96]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.plot(zoom["timestamp"], zoom["soil_moisture"], "o-", ms=3, lw=0.9,
            color="#9ecae1", label="raw")
    ax.plot(zoom["timestamp"], zoom["soil_moisture_smooth"], lw=2.0,
            color="#08519c", label="moving average (w=3)")
    ax.set_ylabel("Soil moisture (m$^3$/m$^3$)")
    ax.set_title("Denoising with a 3-point moving average")
    ax.set_xlabel("Time (UTC+8)")
    ax.legend()
    fig.autofmt_xdate()
    fig.savefig(OUT / "fig2_denoise.png")
    plt.close(fig)


def fig_prediction():
    p = pd.read_csv(ROOT / "analysis" / "predictions.csv", parse_dates=["target_time"])
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.plot(p["target_time"], p["true"], "k-", lw=1.2, label="measured")
    ax.plot(p["target_time"], p["linear"], "--", lw=1.0, label="linear regression")
    ax.plot(p["target_time"], p["lstm"], "-.", lw=1.0, label="LSTM")
    ax.set_ylabel("Soil moisture (m$^3$/m$^3$)")
    ax.set_xlabel("Target time (UTC+8)")
    ax.set_title("12-hour-ahead forecast over the whole test set")
    ax.legend(fontsize=8)
    fig.autofmt_xdate()
    fig.savefig(OUT / "fig3_prediction.png")
    plt.close(fig)


def fig_loss():
    h = pd.read_csv(ROOT / "analysis" / "loss_history.csv")
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(h["epoch"], h["loss"], color="#2ca02c")
    ax.set_yscale("log")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("MSE loss (normalised)")
    ax.set_title("LSTM training loss")
    fig.savefig(OUT / "fig4_loss.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_timeseries_48h()
    fig_denoise()
    fig_prediction()
    fig_loss()
    print("figures written to", OUT)
