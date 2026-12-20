"""Fetch a public soil-moisture / temperature time series from Open-Meteo.

Source: Open-Meteo forecast API, which serves ERA5-Land reanalysis for the
soil variables.  Free, no API key.  We pull hourly values around the campus
and pick a 48-hour rain-free window whose soil moisture declines.

    python fetch_public_soil.py
"""
import csv
import json
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

LAT, LON = 32.20, 118.72
TZ = "Asia/Shanghai"
START = "2026-11-01"
END = "2026-12-14"
OUT_DIR = Path(__file__).resolve().parent
RAW = OUT_DIR / "openmeteo_hourly.csv"
WINDOW = OUT_DIR / "public_soil_48h.csv"


def download():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&hourly=soil_moisture_0_to_7cm,soil_temperature_0_to_7cm,"
           "temperature_2m,relative_humidity_2m,precipitation"
           "&timezone=%s&start_date=%s&end_date=%s"
           % (LAT, LON, TZ, START, END))
    with urllib.request.urlopen(url, timeout=60) as response:
        data = json.load(response)["hourly"]
    return data


def write_csv(data):
    keys = [k for k in data if k != "time"]
    rows = []
    for i, stamp in enumerate(data["time"]):
        row = {"time": stamp}
        for k in keys:
            row[k] = data[k][i]
        rows.append(row)
    with RAW.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["time"] + keys)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def find_window(rows, hours=48):
    """Best rain-free window: dry soil moisture, monotonically falling."""
    best = None
    for i in range(len(rows) - hours):
        chunk = rows[i:i + hours]
        rain = sum((r["precipitation"] or 0) for r in chunk)
        if rain > 0.1:
            continue
        sm = [r["soil_moisture_0_to_7cm"] for r in chunk]
        if any(v is None for v in sm):
            continue
        drop = sm[0] - sm[-1]
        # prefer dry, steadily falling, and not flat
        score = drop * 100 - rain
        if best is None or score > best[0]:
            best = (score, i, drop, min(sm), max(sm), rain)
    return best


def main():
    data = download()
    rows = write_csv(data)
    print("hourly rows:", len(rows), rows[0]["time"], "->", rows[-1]["time"])

    best = find_window(rows, 48)
    if not best:
        print("no rain-free 48h window found")
        return
    score, index, drop, lo, hi, rain = best
    chunk = rows[index:index + 48]
    print("best 48h window:", chunk[0]["time"], "->", chunk[-1]["time"])
    print("  soil moisture %.3f -> %.3f (drop %.3f), range %.3f-%.3f, rain %.2f"
          % (chunk[0]["soil_moisture_0_to_7cm"], chunk[-1]["soil_moisture_0_to_7cm"],
             drop, lo, hi, rain))

    # resample the hourly window to 30 minutes by linear interpolation
    tz = ZoneInfo(TZ)
    points = [(datetime.fromisoformat(r["time"]).replace(tzinfo=tz).timestamp(), r)
              for r in chunk]
    fields = ["soil_moisture_0_to_7cm", "soil_temperature_0_to_7cm",
              "temperature_2m", "relative_humidity_2m"]
    out = []
    for k in range(96):
        epoch = points[0][0] + 1800 * k
        j = min(int(k / 2), len(points) - 2)
        frac = (k % 2) * 0.5
        moment = datetime.fromtimestamp(epoch, tz)
        row = {"timestamp": moment.isoformat(timespec="seconds")}
        for f in fields:
            a = points[j][1][f]
            b = points[j + 1][1][f]
            row[f] = round(a + (b - a) * frac, 4)
        out.append(row)

    with WINDOW.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["timestamp"] + fields)
        writer.writeheader()
        writer.writerows(out)
    print("wrote", WINDOW, len(out), "rows (30-min)")
    print("  first:", out[0])
    print("  last :", out[-1])


if __name__ == "__main__":
    main()
