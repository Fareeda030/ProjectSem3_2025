"""Quick experiments: which feature set / LSTM size gives sensible metrics."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lstm_numpy import LSTM  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def smooth(v, w=3):
    return pd.Series(v).rolling(w, center=True, min_periods=1).mean().to_numpy()


def prep(path, lookback=12, horizon=24):
    df = pd.read_csv(path)
    sm = df["soil_moisture_0_to_7cm"].to_numpy(float)
    st = df["soil_temperature_0_to_7cm"].to_numpy(float)
    sm_s, st_s = smooth(sm), smooth(st)
    sm_lo, sm_hi = sm_s.min(), sm_s.max()
    st_lo, st_hi = st_s.min(), st_s.max()
    sm_n = (sm_s - sm_lo) / (sm_hi - sm_lo)
    st_n = (st_s - st_lo) / (st_hi - st_lo)
    xs, ys, idx = [], [], []
    for i in range(len(sm_n) - lookback - horizon + 1):
        xs.append(np.stack([sm_n[i:i + lookback], st_n[i:i + lookback]], axis=1))
        ys.append(sm_n[i + lookback - 1 + horizon])
        idx.append(i)
    return (np.asarray(xs), np.asarray(ys)[:, None], np.asarray(idx),
            (sm_lo, sm_hi), df)


def metrics(y, p):
    e = p - y
    return dict(rmse=float(np.sqrt((e ** 2).mean())), mae=float(np.abs(e).mean()),
                r2=float(1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum()))


def report(name, X, Y, sm_lo, sm_hi, split=0.7):
    n = len(X)
    nt = int(n * split)
    den = lambda v: v * (sm_hi - sm_lo) + sm_lo
    y = den(Y[:, 0])
    print("\n==", name, "n=%d train=%d test=%d" % (n, nt, n - nt))

    # LR variants
    for label, feat in [
        ("flat24", X.reshape(n, -1)),
        ("last+slope", np.stack([X[:, -1, 0], X[:, -1, 1],
                                 X[:, -1, 0] - X[:, 0, 0]], axis=1)),
    ]:
        A = np.concatenate([feat, np.ones((n, 1))], axis=1)
        coef, *_ = np.linalg.lstsq(A[:nt], Y[:nt], rcond=None)
        p = den((A @ coef)[:, 0])
        print("  LR %-10s test %s" % (label, {k: round(v, 5) for k, v in metrics(y[nt:], p[nt:]).items()}))

    for hid, epochs, lr in [(8, 500, 0.02), (8, 2000, 0.01), (16, 2000, 0.01)]:
        net = LSTM(n_in=X.shape[2], n_hid=hid, seed=3)
        net.fit(X[:nt], Y[:nt], epochs=epochs, lr=lr)
        p = den(net.predict(X)[:, 0])
        print("  LSTM h=%d ep=%d lr=%.2f test %s" % (hid, epochs, lr,
              {k: round(v, 5) for k, v in metrics(y[nt:], p[nt:]).items()}))


def main():
    for name, path in [("14d", ROOT / "data_public" / "public_soil_14d.csv"),
                       ("44d", ROOT / "data_public" / "public_soil_full.csv")]:
        if not Path(path).exists():
            continue
        X, Y, idx, (lo, hi), df = prep(path)
        report(name, X, Y, lo, hi)


if __name__ == "__main__":
    main()
