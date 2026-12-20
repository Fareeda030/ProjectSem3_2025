"""A small LSTM layer written in NumPy (no TensorFlow / PyTorch needed).

Only what this project needs: one LSTM layer, one linear output, MSE loss,
full-batch Adam.  Shapes: x is (batch, timesteps, features).
"""
import numpy as np


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


class LSTM:
    def __init__(self, n_in, n_hid, seed=0):
        rng = np.random.default_rng(seed)
        scale = 1.0 / np.sqrt(n_hid)
        self.n_in, self.n_hid = n_in, n_hid
        self.Wx = rng.normal(0, scale, (n_in, 4 * n_hid))
        self.Wh = rng.normal(0, scale, (n_hid, 4 * n_hid))
        self.b = np.zeros(4 * n_hid)
        self.Wy = rng.normal(0, scale, (n_hid, 1))
        self.by = np.zeros(1)
        # Adam state
        self.params = dict(Wx=self.Wx, Wh=self.Wh, b=self.b, Wy=self.Wy, by=self.by)
        self.m = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.t = 0

    # ---------------------------------------------------------------- forward
    def forward(self, x):
        B, T, _ = x.shape
        H = self.n_hid
        h = np.zeros((B, H))
        c = np.zeros((B, H))
        xp = x @ self.Wx + self.b          # (B, T, 4H)
        cache = []
        for t in range(T):
            a = xp[:, t] + h @ self.Wh
            i = sigmoid(a[:, 0:H])
            f = sigmoid(a[:, H:2 * H])
            g = np.tanh(a[:, 2 * H:3 * H])
            o = sigmoid(a[:, 3 * H:4 * H])
            c_new = f * c + i * g
            tc = np.tanh(c_new)
            h_new = o * tc
            cache.append((h, c, i, f, g, o, tc))
            h, c = h_new, c_new
        y = h @ self.Wy + self.by
        return y, dict(xp=xp, h_last=h, cache=cache)

    # --------------------------------------------------------------- backward
    def backward(self, dy, state):
        xp, h_last, cache = state["xp"], state["h_last"], state["cache"]
        B, T, _ = xp.shape
        H = self.n_hid
        gWx = np.zeros_like(self.Wx)
        gWh = np.zeros_like(self.Wh)
        gb = np.zeros_like(self.b)
        gWy = h_last.T @ dy
        gby = dy.sum(axis=0)
        dh = dy @ self.Wy.T
        dc = np.zeros_like(dh)
        dxp = np.zeros_like(xp)
        for t in reversed(range(T)):
            h_prev, c_prev, i, f, g, o, tc = cache[t]
            do = dh * tc
            dc = dc + dh * o * (1 - tc ** 2)
            di = dc * g
            df = dc * c_prev
            dg = dc * i
            dc_prev = dc * f
            di = di * i * (1 - i)
            df = df * f * (1 - f)
            dg = dg * (1 - g ** 2)
            do = do * o * (1 - o)
            dgates = np.concatenate([di, df, dg, do], axis=1)
            dxp[:, t] = dgates
            gWh += h_prev.T @ dgates
            gb += dgates.sum(axis=0)
            dh = dgates @ self.Wh.T
            dc = dc_prev
        x = state["x"]
        gWx = x.reshape(-1, x.shape[-1]).T @ dxp.reshape(-1, 4 * H)
        return dict(Wx=gWx, Wh=gWh, b=gb, Wy=gWy, by=gby)

    # -------------------------------------------------------------------- fit
    def fit(self, x, y, epochs=400, lr=0.01, verbose=False):
        n = len(x)
        history = []
        for epoch in range(epochs):
            out, state = self.forward(x)
            state["x"] = x
            loss = float(np.mean((out - y) ** 2))
            history.append(loss)
            dy = 2 * (out - y) / (n * y.shape[1])
            grads = self.backward(dy, state)
            self._adam(grads, lr)
            if verbose and epoch % 50 == 0:
                print("  epoch %4d  loss %.6f" % (epoch, loss))
        self.history = history
        return loss

    def _adam(self, grads, lr, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for k in self.params:
            g = grads[k]
            self.m[k] = beta1 * self.m[k] + (1 - beta1) * g
            self.v[k] = beta2 * self.v[k] + (1 - beta2) * (g ** 2)
            mhat = self.m[k] / (1 - beta1 ** self.t)
            vhat = self.v[k] / (1 - beta2 ** self.t)
            self.params[k] -= lr * mhat / (np.sqrt(vhat) + eps)
        self.Wx, self.Wh, self.b = self.params["Wx"], self.params["Wh"], self.params["b"]
        self.Wy, self.by = self.params["Wy"], self.params["by"]

    def predict(self, x):
        y, _ = self.forward(x)
        return y


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    T = 20
    t = np.arange(400)
    data = np.sin(t / 15.0) + 0.1 * rng.normal(size=400)
    X = np.stack([data[i:i + T] for i in range(380)])
    Y = data[T:T + 380][:, None]
    X = (X - X.min()) / (X.max() - X.min())
    Y = (Y - Y.min()) / (Y.max() - Y.min())
    net = LSTM(1, 8, seed=1)
    net.fit(X[:280, :, None], Y[:280], epochs=200, lr=0.02, verbose=True)
    pred = net.predict(X[280:, :, None])
    print("test RMSE (normalised):", float(np.sqrt(np.mean((pred - Y[280:]) ** 2))))
