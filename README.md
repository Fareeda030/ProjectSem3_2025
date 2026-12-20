# Project Semester 3 — Soil Moisture Logger

Raspberry Pi 5 data acquisition for the *Plant Moisture Sensor Prediction*
project. One CSV row every 30 minutes, timestamped in local time with the UTC
offset, appended to `data/raw.csv`.

```
main.py            the logger (ADS1115 over I2C)
fetch_weather.py   fills the temperature column from the Open-Meteo API
data/raw.csv       generated while running
```

## Hardware

| Part | Note |
|---|---|
| Raspberry Pi 5 | GPIO is digital only — the board has **no ADC** |
| Soil moisture probe | FC-28 / YL-69: fork probe + LM393 board (`AO DO GND VCC`) |
| ADS1115 | 16-bit I2C ADC — required to read the probe's analog `AO` pin |

The probe's `DO` pin is a comparator output (0 or 1) and cannot produce a
trend, so only `AO` is used.

## Wiring

| From | To |
|---|---|
| Probe `VCC` | 3.3 V — pin 1 |
| Probe `GND` | GND — pin 6 |
| Probe `AO` | ADS1115 `A0` |
| Probe `DO` | not connected |
| ADS1115 `VDD` | 3.3 V — pin 1 |
| ADS1115 `GND` | GND — pin 6 |
| ADS1115 `SDA` | GPIO2 / SDA1 — pin 3 |
| ADS1115 `SCL` | GPIO3 / SCL1 — pin 5 |
| ADS1115 `ADDR` | GND — pin 6 (address `0x48`) |

Use 3.3 V everywhere. At 5 V the `AO` voltage can exceed the ADC rating.

## Setup

```bash
sudo raspi-config nonint do_i2c 0
sudo timedatectl set-timezone Asia/Shanghai
sudo reboot
```

```bash
i2cdetect -y 1                 # expect 48
sudo apt install -y python3-smbus2 i2c-tools
```

## Usage

```bash
python3 main.py --check        # 5 quick reads, verify the wiring
python3 main.py --once         # write one row
python3 main.py                # sample every 30 min until Ctrl+C
python3 main.py --simulate     # no hardware: exercise the loop
```

`--check` prints five readings. Judge them as follows:

| Reading | Meaning |
|---|---|
| `raw` between a few hundred and ~30000, changing | correct — you are reading `AO` |
| `raw` is 0 or 1 | you wired `DO`; move the wire to `AO` |
| every reading identical | `AO` is not on the ADC, or there is no common ground |
| `raw` near 32767 | the sensor is on 5 V; switch it to 3.3 V |

## Calibration

`DRY` and `WET` in `main.py` are only starting values; every probe differs.

1. Dry the probe, hold it in the air, run `--check`, copy the voltage into `DRY`.
2. Dip the prongs in a glass of water, copy that voltage into `WET`.

```
moisture_pct = clamp((DRY - volts) / (DRY - WET) * 100, 0, 100)
```

## Temperature

The logger records soil moisture only. `fetch_weather.py` downloads hourly air
temperature for the site and interpolates it onto the same 30-minute grid:

```bash
python3 fetch_weather.py       # data/raw.csv -> data/weather.csv
```

```python
df = pd.read_csv("data/raw.csv", parse_dates=["timestamp"]).merge(
    pd.read_csv("data/weather.csv", parse_dates=["timestamp"]), on="timestamp")
```

## Running for days

```bash
tmux new -s soil          # detach with Ctrl+B then D
python3 main.py
```

Or install the service so it survives reboots and power cuts:

```bash
sudo cp systemd/soil-logger.service /etc/systemd/system/
sudo sed -i "s|/home/pi/ProjectSem3_2025|$PWD|g; s|^User=pi$|User=$USER|" \
     /etc/systemd/system/soil-logger.service
sudo systemctl daemon-reload
sudo systemctl enable --now soil-logger
journalctl -u soil-logger -f
```

Restarting never overwrites data: the CSV is opened in append mode and the
header is written only when the file is empty.

## CSV columns

| Column | Meaning |
|---|---|
| `timestamp` | local ISO-8601 with offset, e.g. `2026-12-12T21:30:00+08:00` |
| `moisture_raw` | raw ADC value, −32768…32767 |
| `moisture_voltage` | probe `AO` voltage in volts |
| `moisture_pct` | calibrated soil moisture, 100 = soaking wet |

## Note on simulated data

`--simulate` produces synthetic readings. It is useful for rehearsing the
pipeline before the hardware arrives, but any synthetic data used in the
report must be declared as such.
