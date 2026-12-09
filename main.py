#!/usr/bin/env python3
"""Soil Moistrue logger program"""
import csv
import math
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path

BUS = 1
ADDR = 0x48
CHANNEL = 0                 # A0
FULL_SCALE = 4.096          # ADS1115 gain range, volts
DRY = 2.70                  # probe in air   -> 0 %
WET = 1.00                  # probe in water -> 100 %
INTERVAL = 30 * 60          # seconds between samples
CSV_PATH = Path(__file__).resolve().parent / "data" / "raw.csv"
FIELDS = ["timestamp", "moisture_raw", "moisture_voltage", "moisture_pct"]


def read_voltage(bus):
    """One single-shot, single-ended conversion on A0."""
    config = (0x8000                # start a conversion
              | ((4 + CHANNEL) << 12)   # MUX: AINx against GND
              | (1 << 9)                # PGA: +-4.096 V
              | 0x0100                  # single-shot mode
              | (4 << 5)                # 128 samples per second
              | 3)                      # comparator disabled
    bus.write_i2c_block_data(ADDR, 0x01, [config >> 8, config & 0xFF])
    time.sleep(0.02)
    hi, lo = bus.read_i2c_block_data(ADDR, 0x00, 2)
    raw = (hi << 8) | lo
    if raw >= 0x8000:               # two's complement: negative values
        raw -= 0x10000
    return raw, raw / 32768.0 * FULL_SCALE


def moisture(volts):
    """Map probe voltage to 0-100 %."""
    return max(0.0, min(100.0, (DRY - volts) / (DRY - WET) * 100.0))


def sample(bus):
    raw, volts = read_voltage(bus)
    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moisture_raw": raw,
        "moisture_voltage": round(volts, 3),
        "moisture_pct": round(moisture(volts), 1),
    }


def append(row):
    """Append one row and force it to disk, so a power cut loses nothing."""
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    empty = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with CSV_PATH.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if empty:
            writer.writeheader()
        writer.writerow(row)
        handle.flush()
        os.fsync(handle.fileno())


class FakeBus:
    """Stand-in bus, so the loop can be tested before the ADC arrives."""

    def write_i2c_block_data(self, *args):
        pass

    def read_i2c_block_data(self, *args):
        raw = int(2.60 / FULL_SCALE * 32767) + random.randint(-60, 60)
        return [raw >> 8, raw & 0xFF]


def main():
    args = sys.argv[1:]
    if "--simulate" in args:
        bus = FakeBus()
    else:
        from smbus2 import SMBus
        bus = SMBus(BUS)

    if "--check" in args:
        for _ in range(5):
            row = sample(bus)
            print("raw=%-7s V=%-6s %5s%%" % (row["moisture_raw"],
                  row["moisture_voltage"], row["moisture_pct"]))
            time.sleep(0.5)
        print("raw must sit between 0 and 32767; 0/1 means the DO pin, "
              "~32767 means the sensor is on 5 V")
        return

    while True:
        row = sample(bus)
        append(row)
        print(row["timestamp"], "%.1f%%" % row["moisture_pct"], flush=True)
        if "--once" in args:
            return
        now = time.time()
        time.sleep((math.floor(now / INTERVAL) + 1) * INTERVAL - now)


if __name__ == "__main__":
    main()
