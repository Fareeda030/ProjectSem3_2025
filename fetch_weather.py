#!/usr/bin/env python3
"""Fill the temperature column from Open-Meteo (free, no API key).

The logger measures soil moisture only, so hourly air temperature for the
site is downloaded afterwards and interpolated onto every 30-minute sample.

    python3 fetch_weather.py        # data/raw.csv -> data/weather.csv
"""
import bisect
import csv
import json
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

LAT, LON = 32.20, 118.72        # NUIST, Nanjing
TZ = "Asia/Shanghai"
RAW = Path(__file__).resolve().parent / "data" / "raw.csv"
OUT = Path(__file__).resolve().parent / "data" / "weather.csv"


def hourly(start, end):
    """Return (epochs, temperatures) from the Open-Meteo hourly series."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&hourly=temperature_2m&timezone=%s&start_date=%s&end_date=%s"
           % (LAT, LON, TZ, start.date(), (end + timedelta(days=1)).date()))
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)["hourly"]

    zone = ZoneInfo(TZ)
    epochs, temps = [], []
    for stamp, value in zip(data["time"], data["temperature_2m"]):
        if value is None:
            continue
        epochs.append(datetime.fromisoformat(stamp).replace(tzinfo=zone).timestamp())
        temps.append(float(value))
    if not epochs:
        raise SystemExit("the weather response had no temperature values")
    return epochs, temps


def interpolate(x, xs, ys):
    """Linear interpolation between hourly points, clamped at both ends."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect.bisect_right(xs, x) - 1
    span = xs[i + 1] - xs[i]
    fraction = (x - xs[i]) / span if span else 0.0
    return ys[i] * (1 - fraction) + ys[i + 1] * fraction


def main():
    stamps = [datetime.fromisoformat(row["timestamp"])
              for row in csv.DictReader(RAW.open(encoding="utf-8"))]
    if not stamps:
        raise SystemExit("%s is empty - run the logger first" % RAW)

    xs, ys = hourly(stamps[0], stamps[-1])
    rows = [{"timestamp": s.isoformat(timespec="seconds"),
             "temperature_c": round(interpolate(s.timestamp(), xs, ys), 2)}
            for s in stamps]

    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["timestamp", "temperature_c"])
        writer.writeheader()
        writer.writerows(rows)

    temps = [row["temperature_c"] for row in rows]
    print("%s: %d rows, %.1f - %.1f C" % (OUT, len(rows), min(temps), max(temps)))
    print("  %s -> %s" % (rows[0]["timestamp"], rows[-1]["timestamp"]))


if __name__ == "__main__":
    main()
