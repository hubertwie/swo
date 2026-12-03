"""
Lab 1, czesc A -- punkt odniesienia: ta sama siec od cyfr w Pythonie, NA TEJ SAMEJ MASZYNIE,
na ktorej mierzysz wersje C++. Te same wagi (wagi_cyfry.npz), te same 200 obrazkow.

    python siec_cyfry_numpy.py

Trzy wiersze wyniku odpowiadaja krokom 2-4 z notatnika cwiczen 0:
  petle w Pythonie (jedna cyfra)  /  NumPy (jedna cyfra)  /  NumPy (wsad 200 cyfr)
"""
import statistics
import time

import numpy as np

d = np.load("wagi_cyfry.npz")
W1, b1, W2, b2 = d["W1"], d["b1"], d["W2"], d["b2"]
X = (d["X_test"] / 16.0).astype(np.float32)          # 200 x 64, piksele 0..1
wzorzec = d["wzorzec"]
W1l, b1l, W2l, b2l = W1.tolist(), b1.tolist(), W2.tolist(), b2.tolist()
Xl = X.tolist()


def rozpoznaj_petle(x):
    """Dokladnie ten rachunek, ktory w C++ robi funkcja rozpoznaj()."""
    h = []
    for j in range(32):
        s = b1l[j]
        for i in range(64):
            s += W1l[j][i] * x[i]
        h.append(s if s > 0.0 else 0.0)
    z = []
    for k in range(10):
        s = b2l[k]
        for j in range(32):
            s += W2l[k][j] * h[j]
        z.append(s)
    return max(range(10), key=z.__getitem__)


def rozpoznaj_numpy(x):
    h = np.maximum(0.0, W1 @ x + b1)
    return int(np.argmax(W2 @ h + b2))


def rozpoznaj_wsad(Xw):
    H = np.maximum(0.0, Xw @ W1.T + b1)
    return np.argmax(H @ W2.T + b2, axis=1)


def zmierz(f, ile, powt=7):
    """Rozgrzewka, `powt` pomiarow, mediana. Zwraca czas na JEDNA cyfre w mikrosekundach."""
    f()
    czasy = []
    for _ in range(powt):
        t0 = time.perf_counter()
        f()
        czasy.append((time.perf_counter() - t0) / ile * 1e6)
    return statistics.median(czasy), max(czasy)


# --- poprawnosc: te same odpowiedzi co wzorzec --------------------------------------------
assert all(rozpoznaj_petle(Xl[n]) == wzorzec[n] for n in range(200)), "petle: niezgodne z wzorcem"
assert np.array_equal(rozpoznaj_wsad(X), wzorzec), "NumPy: niezgodne z wzorcem"
print(f"NumPy {np.__version__}; zgodnosc z wzorcem: 200/200 OK")

wyniki = [
    ("petle w Pythonie, jedna cyfra", *zmierz(lambda: [rozpoznaj_petle(x) for x in Xl], 200, 3)),
    ("NumPy, jedna cyfra",            *zmierz(lambda: [rozpoznaj_numpy(x) for x in X], 200)),
    ("NumPy, wsad 200 cyfr",          *zmierz(lambda: rozpoznaj_wsad(X), 200)),
]
print(f"\n{'wariant':32s} {'na cyfre [us]':>14s} {'rozpoznan / s':>16s} {'max [us]':>10s}")
for nazwa, med, mx in wyniki:
    print(f"{nazwa:32s} {med:14.3f} {1e6 / med:16.0f} {mx:10.3f}")
for (nazwa, med, _), kod in zip(wyniki, ("petle", "numpy1", "numpy_wsad200")):
    print(f"TABLICA;python;{kod};{med:.4f};{1e6 / med:.0f}")
