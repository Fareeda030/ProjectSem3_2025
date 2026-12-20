"""Build the modelling dataset from the cached hourly Open-Meteo series.

Picks the longest rain-free stretch (2026-11-18 12:00 -> 2026-12-02 16:00,
341 h, soil moisture falling 0.372 -> 0.261) and resamples it to the
30-minute sampling interval used by the assignment.
"""
import csv
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE / "openmeteo_hourly.csv"
OUT = HERE / "public_soil_14d.csv"

START = "2026-11-18 12:00:00"
END = "2026-12-02 16:00:00"
FIELDS = ["soil_moisture_0_to_7cm", "soil_temperature_0_to_7cm",
          "temperature_2m", "relative_humidity_2m"]


def main():
    df = pd.read_csv(SRC)
    df["time"] = pd.to_datetime(df["time"])
    seg = df[(df["time"] >= START) & (df["time"] <= END)].reset_index(drop=True)
    print("hourly rows in window:", len(seg), seg["time"].iloc[0], "->", seg["time"].iloc[-1])

    seg = seg.set_index("time").asfreq("30min")
    seg[FIELDS] = seg[FIELDS].interpolate(method="linear", limit_direction="both")
    seg = seg.reset_index()
    seg = seg.rename(columns={"time": "timestamp"})
    seg["timestamp"] = seg["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    seg[["timestamp"] + FIELDS].to_csv(OUT, index=False, quoting=csv.QUOTE_MINIMAL)
    print("wrote", OUT, len(seg), "rows")
    print("  moisture %.3f -> %.3f" % (seg["soil_moisture_0_to_7cm"].iloc[0],
                                       seg["soil_moisture_0_to_7cm"].iloc[-1]))
    print("  timestamps:", seg["timestamp"].iloc[0], "->", seg["timestamp"].iloc[-1])


if __name__ == "__main__":
    main()
