# Project Semester 3 - Soil Moisture Logger

This is the data collection part of the Project Semester 3 assignment.
A Raspberry Pi records soil moisture every 30 minutes and stores it in a CSV
file. The data is then used to train a linear regression model and a small
LSTM to predict soil moisture 12 hours ahead.

## Hardware

- Raspberry Pi 5
- ADS1115 16-bit ADC (I2C, address 0x48)
- YL-69 / FC-28 soil moisture sensor (uses the AO output)
- A potted plant

The ADS1115 is needed because the Raspberry Pi has no analog input.

## Software

- Python 3
- smbus2 (I2C driver)
- pandas, numpy, matplotlib (analysis)
- Air temperature is read from the Open-Meteo API

## Files

- `main.py` - logger: reads soil moisture and air temperature, writes data/raw.csv
- `fetch_weather.py` - gets hourly air temperature from Open-Meteo
- `analysis/` - preprocessing, linear regression, LSTM and figures

## Usage

```bash
python3 main.py --check      # check the wiring
python3 main.py --once       # record one row
python3 main.py              # record a row every 30 minutes
python3 main.py --interval 1 # 1 minute interval, for a short test
python3 main.py --simulate   # test without hardware
```
