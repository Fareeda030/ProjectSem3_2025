"""Preprocessing, linear regression and LSTM for the public soil dataset.

Input : data_public/public_soil_48h.csv  (96 rows, 30-minute interval)
Output: analysis/results.json, analysis/predictions.csv

Task: from the previous 6 hours (12 samples) of soil moisture and soil
temperature, predict soil moisture 12 hours ahead (24 samples).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from lstm_numpy import LSTM

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data_public" / "public_soil_full.csv"
OUT = Path(__file__).resolve().parent

LOOKBACK = 12       # 6 hours of history
HORIZON = 24        # predict 12 hours ahead
SMOOTH_WINDOW = 3   # moving average, 3 samples = 1.5 hours
TRAIN_FRACTION = 0.7


def smooth(values, window):
    return pd.Series(values).rolling(window, center=True, min_periods=1).mean().to_numpy()


def minmax_fit(values):
    lo, hi = float(np.min(values)), float(np.max(values))
    return lo, hi, (values - lo) / (hi - lo)


def make_windows(sm_norm, st_norm):
    xs, ys = [], []
    last = len(sm_norm) - HORIZON - LOOKBACK + 1
    for i in range(last):
        feature = np.stack([sm_norm[i:i + LOOKBACK], st_norm[i:i + LOOKBACK]], axis=1)
        xs.append(feature)
        ys.append(sm_norm[i + LOOKBACK - 1 + HORIZON])
    return np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64)[:, None]


def metrics(y_true, y_pred):
    err = y_pred - y_true
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((y_true - y_true.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return {"rmse": rmse, "mae": mae, "r2": r2}


def main():
    df = pd.read_csv(DATA)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    raw_sm = df["soil_moisture_0_to_7cm"].to_numpy(dtype=float)
    raw_st = df["soil_temperature_0_to_7cm"].to_numpy(dtype=float)
    air = df["temperature_2m"].to_numpy(dtype=float)
    rh = df["relative_humidity_2m"].to_numpy(dtype=float)

    # --- preprocessing -----------------------------------------------------
    sm_smooth = smooth(raw_sm, SMOOTH_WINDOW)
    st_smooth = smooth(raw_st, SMOOTH_WINDOW)
    sm_lo, sm_hi, sm_norm = minmax_fit(sm_smooth)
    st_lo, st_hi, st_norm = minmax_fit(st_smooth)

    # --- windows -----------------------------------------------------------
    X, Y = make_windows(sm_norm, st_norm)
    n = len(X)
    n_train = int(round(n * TRAIN_FRACTION))
    X_train, X_test = X[:n_train], X[n_train:]
    Y_train, Y_test = Y[:n_train], Y[n_train:]

    # --- linear regression (least squares, simple features) ----------------
    # 3 predictors: last soil moisture, last soil temperature, and how much the
    # moisture fell over the 6-hour window.
    lr_feat = np.stack([X[:, -1, 0], X[:, -1, 1], X[:, -1, 0] - X[:, 0, 0]], axis=1)
    lr_X = np.concatenate([lr_feat, np.ones((n, 1))], axis=1)
    coef, *_ = np.linalg.lstsq(lr_X[:n_train], Y_train, rcond=None)
    lr_pred_norm = lr_X @ coef

    # --- LSTM --------------------------------------------------------------
    lstm = LSTM(n_in=X.shape[2], n_hid=8, seed=3)
    lstm.fit(X_train, Y_train, epochs=500, lr=0.02)
    lstm_pred_norm = lstm.predict(X)
    loss_history = lstm.history

    def denorm(v):
        return v * (sm_hi - sm_lo) + sm_lo

    true_all = denorm(Y[:, 0])
    lr_all = denorm(lr_pred_norm[:, 0])
    lstm_all = denorm(lstm_pred_norm[:, 0])

    test = slice(n_train, n)
    res = {
        "n_samples": int(n),
        "n_train": int(n_train),
        "n_test": int(n - n_train),
        "lookback": LOOKBACK,
        "horizon": HORIZON,
        "smooth_window": SMOOTH_WINDOW,
        "stats": {
            "soil_moisture_mean": float(raw_sm.mean()),
            "soil_moisture_std": float(raw_sm.std(ddof=1)),
            "soil_moisture_min": float(raw_sm.min()),
            "soil_moisture_max": float(raw_sm.max()),
            "soil_temp_mean": float(raw_st.mean()),
            "soil_temp_std": float(raw_st.std(ddof=1)),
            "soil_temp_min": float(raw_st.min()),
            "soil_temp_max": float(raw_st.max()),
            "air_temp_mean": float(air.mean()),
            "air_temp_std": float(air.std(ddof=1)),
            "air_temp_min": float(air.min()),
            "air_temp_max": float(air.max()),
            "rh_mean": float(rh.mean()),
            "rh_std": float(rh.std(ddof=1)),
            "rh_min": float(rh.min()),
            "rh_max": float(rh.max()),
        },
        "linear_regression": {
            "test": metrics(true_all[test], lr_all[test]),
            "train": metrics(true_all[:n_train], lr_all[:n_train]),
            "coefficients": [float(c) for c in coef[:, 0]],
        },
        "lstm": {
            "test": metrics(true_all[test], lstm_all[test]),
            "train": metrics(true_all[:n_train], lstm_all[:n_train]),
        },
    }

    # --- save ---------------------------------------------------------------
    (OUT / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    idx = np.arange(n_train, n)
    pred_df = pd.DataFrame({
        "target_time": df["timestamp"].iloc[idx + LOOKBACK - 1 + HORIZON].to_numpy(),
        "true": true_all[test],
        "linear": lr_all[test],
        "lstm": lstm_all[test],
    })
    pred_df.to_csv(OUT / "predictions.csv", index=False)

    series = pd.DataFrame({
        "timestamp": df["timestamp"],
        "soil_moisture": raw_sm,
        "soil_moisture_smooth": sm_smooth,
        "soil_temp": raw_st,
        "air_temp": air,
        "rh": rh,
    })
    series.to_csv(OUT / "series.csv", index=False)
    pd.DataFrame({"epoch": np.arange(len(loss_history)), "loss": loss_history}).to_csv(
        OUT / "loss_history.csv", index=False)

    print(json.dumps(res, indent=2))
    print()
    print(pred_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
