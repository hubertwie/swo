"""Model referencyjny sieci od cyfr (64 -> 32 -> 10) dla lab 5: ta sama arytmetyka co w oprogramowaniu ESP32-S3.

Dwa warianty:
  * float32: siec z lab 1 (wejscie = piksel / 16), tak liczy wariant `f` na ESP32-S3;
  * int8: wagi i biasy calkowite jak na lab 4 (symetrycznie, skala na warstwe, K = 6),
    z jedna roznica: przesuniecie aktywacji ZAOKRAGLA (+32 przed >> 6) zamiast obcinac,
    bo tak liczy biblioteka ESP-NN (i tak zalecal W4). Cyfry: 200/200 te same co na lab 4.

Wagi czyta z dane/wagi_cyfry.npz (plik z lab 1); kwantyzacje powtarza za kazdym razem (deterministyczna).
"""
import numpy as np

K = 6            # przesuniecie aktywacji warstwy 1 (kalibracja na 1797 cyfrach, lab 4)
ZAOKR = 1 << (K - 1)   # +32: zaokraglenie zamiast obciecia (W4, lab 4 pytanie o zaokraglenie)


def wczytaj(plik='dane/wagi_cyfry.npz'):
    d = np.load(plik)
    return {k: d[k] for k in d.files}


def kwantyzuj(W1, b1, W2, b2):
    """Zwraca wagi calkowite dokladnie jak `przemiatanie.py --zapisz 8` z lab 4 (K = 6)."""
    s1 = 127.0 / np.abs(W1).max()
    s2 = 127.0 / np.abs(W2).max()
    W1q = np.round(W1 * s1).astype(np.int64)
    W2q = np.round(W2 * s2).astype(np.int64)
    b1q = np.round(b1 * s1 * 16).astype(np.int64)                 # siec uczona na x/16, piksel 0..16
    b2q = np.round(b2 * s2 * s1 * 16 / (1 << K)).astype(np.int64)  # aktywacja h = (acc + b) >> K
    return W1q, b1q, W2q, b2q, s1, s2


class Model:
    def __init__(self, plik='dane/wagi_cyfry.npz'):
        d = wczytaj(plik)
        self.W1, self.b1, self.W2, self.b2 = d['W1'], d['b1'], d['W2'], d['b2']
        self.X_test, self.y_test = d['X_test'], d['y_test']
        self.W1q, self.b1q, self.W2q, self.b2q, self.s1, self.s2 = kwantyzuj(self.W1, self.b1, self.W2, self.b2)

    # --- int8: dokladnie to, co liczy uklad (warianty i, a, n) ---
    def int8(self, X):
        """X: (n, 64) piksele 0..16. Zwraca (wyniki int32 (n, 10), aktywacje h (n, 32))."""
        X = np.asarray(X, dtype=np.int64).reshape(-1, 64)
        acc = X @ self.W1q.T + self.b1q + ZAOKR
        h = np.clip(acc >> K, 0, 255)
        out = h @ self.W2q.T + self.b2q
        return out, h

    # --- float32: wariant f (ta sama kolejnosc sumowania co petla w C, bez gwarancji co do bitu) ---
    def float32(self, X):
        X = np.asarray(X, dtype=np.float32).reshape(-1, 64) / np.float32(16.0)
        h = np.maximum(np.float32(0), X @ self.W1.T + self.b1)
        return h @ self.W2.T + self.b2

    def cyfra_int8(self, X):
        return self.int8(X)[0].argmax(1)

    def cyfra_float(self, X):
        return self.float32(X).argmax(1)


if __name__ == '__main__':
    m = Model()
    o, h = m.int8(m.X_test)
    c = o.argmax(1)
    cf = m.cyfra_float(m.X_test)
    print('int8: trafne %d/200, zgodne z float32 %d/200, max h = %d' % ((c == m.y_test).sum(), (c == cf).sum(), h.max()))
    print('float32: trafne %d/200' % (cf == m.y_test).sum())
    print('K = %d, skale: s1 = %.3f, s2 = %.3f, |b1q| <= %d, |b2q| <= %d' % (K, m.s1, m.s2, np.abs(m.b1q).max(), np.abs(m.b2q).max()))
